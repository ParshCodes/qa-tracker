from datetime import datetime, timezone
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from .config import settings
from .database import get_db
from .import_export import parse_csv, parse_xml, to_csv, to_xml
from .models import Defect, DefectSeverity, DefectStatus, Execution, ExecutionStatus, TestCase, TestRun
from .schemas import (DefectIn, DefectOut, DefectPatch, ExecutionOut, ExecutionUpdate,
                      TestCaseIn, TestCaseOut, TestRunIn, TestRunOut, WebhookPayload)

app = FastAPI(title="QA-Tracker API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health(): return {"status": "ok"}


@app.get("/api/test-cases", response_model=list[TestCaseOut])
def list_cases(q: str | None = None, priority: str | None = None, db: Session = Depends(get_db)):
    stmt = select(TestCase).order_by(TestCase.id.desc())
    if q: stmt = stmt.where(TestCase.title.ilike(f"%{q}%"))
    if priority: stmt = stmt.where(TestCase.priority == priority)
    return db.scalars(stmt).all()


@app.post("/api/test-cases", response_model=TestCaseOut, status_code=201)
def create_case(payload: TestCaseIn, db: Session = Depends(get_db)):
    item = TestCase(**payload.model_dump()); db.add(item); db.commit(); db.refresh(item); return item


@app.post("/api/test-cases/import", status_code=201)
async def import_cases(format: str = Query(pattern="^(csv|xml)$"), file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read()
    try: rows = parse_csv(content) if format == "csv" else parse_xml(content)
    except ValueError as exc: raise HTTPException(422, str(exc)) from exc
    items = [TestCase(**row) for row in rows]; db.add_all(items); db.commit()
    return {"imported": len(items)}


@app.get("/api/test-cases/export")
def export_cases(format: str = Query(pattern="^(csv|xml)$"), db: Session = Depends(get_db)):
    cases = db.scalars(select(TestCase).order_by(TestCase.id)).all()
    content = to_csv(cases) if format == "csv" else to_xml(cases)
    media = "text/csv" if format == "csv" else "application/xml"
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="test-cases.{format}"'})


@app.get("/api/test-cases/{case_id}", response_model=TestCaseOut)
def get_case(case_id: int, db: Session = Depends(get_db)):
    item = db.get(TestCase, case_id)
    if not item: raise HTTPException(404, "Test case not found")
    return item


@app.put("/api/test-cases/{case_id}", response_model=TestCaseOut)
def update_case(case_id: int, payload: TestCaseIn, db: Session = Depends(get_db)):
    item = db.get(TestCase, case_id)
    if not item: raise HTTPException(404, "Test case not found")
    for key, value in payload.model_dump().items(): setattr(item, key, value)
    db.commit(); db.refresh(item); return item


@app.delete("/api/test-cases/{case_id}", status_code=204)
def delete_case(case_id: int, db: Session = Depends(get_db)):
    item = db.get(TestCase, case_id)
    if not item: raise HTTPException(404, "Test case not found")
    db.delete(item); db.commit()


@app.get("/api/test-cases/{case_id}/history")
def execution_history(case_id: int, db: Session = Depends(get_db)):
    if not db.get(TestCase, case_id): raise HTTPException(404, "Test case not found")
    rows = db.execute(select(Execution, TestRun.name).join(TestRun).where(Execution.test_case_id == case_id)
                      .order_by(Execution.executed_at.desc().nullslast())).all()
    return [{"run_id": e.test_run_id, "run_name": name, "status": e.status, "comment": e.comment,
             "executed_at": e.executed_at} for e, name in rows]


@app.get("/api/test-runs", response_model=list[TestRunOut])
def list_runs(db: Session = Depends(get_db)):
    return db.scalars(select(TestRun).options(selectinload(TestRun.executions).selectinload(Execution.test_case))
                      .order_by(TestRun.created_at.desc())).unique().all()


@app.post("/api/test-runs", response_model=TestRunOut, status_code=201)
def create_run(payload: TestRunIn, db: Session = Depends(get_db)):
    ids = set(payload.test_case_ids)
    cases = db.scalars(select(TestCase).where(TestCase.id.in_(ids))).all()
    if len(cases) != len(ids): raise HTTPException(422, "One or more test_case_ids do not exist")
    run = TestRun(**payload.model_dump(exclude={"test_case_ids"}))
    run.executions = [Execution(test_case=tc) for tc in cases]
    db.add(run); db.commit()
    return db.scalar(select(TestRun).where(TestRun.id == run.id).options(selectinload(TestRun.executions).selectinload(Execution.test_case)))


@app.patch("/api/executions/{execution_id}", response_model=ExecutionOut)
def update_execution(execution_id: int, payload: ExecutionUpdate, db: Session = Depends(get_db)):
    execution = db.scalar(select(Execution).where(Execution.id == execution_id).options(selectinload(Execution.test_case)))
    if not execution: raise HTTPException(404, "Execution not found")
    if payload.create_defect and payload.status != ExecutionStatus.FAIL:
        raise HTTPException(422, "A defect can only be created for a failed execution")
    execution.status, execution.comment = payload.status, payload.comment
    execution.executed_at = None if payload.status == ExecutionStatus.NOT_RUN else datetime.now(timezone.utc)
    if payload.create_defect and not execution.defect:
        db.add(Defect(title=f"Failed: {execution.test_case.title}", description=payload.comment,
                      severity=payload.defect_severity, status=DefectStatus.OPEN, source="Test Execution",
                      test_case_id=execution.test_case_id, execution=execution))
    db.commit(); db.refresh(execution); return execution


@app.get("/api/defects", response_model=list[DefectOut])
def list_defects(status: DefectStatus | None = None, severity: DefectSeverity | None = None,
                 test_case_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(Defect).order_by(case((Defect.severity == DefectSeverity.CRITICAL, 0),
        (Defect.severity == DefectSeverity.HIGH, 1), (Defect.severity == DefectSeverity.MEDIUM, 2), else_=3), Defect.created_at.desc())
    if status: stmt = stmt.where(Defect.status == status)
    if severity: stmt = stmt.where(Defect.severity == severity)
    if test_case_id: stmt = stmt.where(Defect.test_case_id == test_case_id)
    return db.scalars(stmt).all()


@app.post("/api/defects", response_model=DefectOut, status_code=201)
def create_defect(payload: DefectIn, db: Session = Depends(get_db)):
    item = Defect(**payload.model_dump()); db.add(item); db.commit(); db.refresh(item); return item


@app.patch("/api/defects/{defect_id}", response_model=DefectOut)
def update_defect(defect_id: int, payload: DefectPatch, db: Session = Depends(get_db)):
    item = db.get(Defect, defect_id)
    if not item: raise HTTPException(404, "Defect not found")
    for key, value in payload.model_dump(exclude_unset=True).items(): setattr(item, key, value)
    db.commit(); db.refresh(item); return item


@app.get("/api/dashboard")
def dashboard(limit: int = Query(5, ge=1, le=20), db: Session = Depends(get_db)):
    runs = db.scalars(select(TestRun).options(selectinload(TestRun.executions)).order_by(TestRun.created_at.desc()).limit(limit)).unique().all()
    trend = []
    for run in reversed(runs):
        counts = {status.value: 0 for status in ExecutionStatus}
        for execution in run.executions: counts[execution.status.value] += 1
        executed = len(run.executions) - counts[ExecutionStatus.NOT_RUN.value]
        trend.append({"id": run.id, "name": run.name, "sprint": run.sprint_name, **counts,
                      "coverage": round(executed / len(run.executions) * 100, 1) if run.executions else 0})
    defect_rows = db.execute(select(Defect.status, func.count()).group_by(Defect.status)).all()
    return {"runs": trend, "defects": [{"status": status.value, "count": count} for status, count in defect_rows],
            "totals": {"test_cases": db.scalar(select(func.count(TestCase.id))), "defects": db.scalar(select(func.count(Defect.id)))}}


@app.post("/api/webhook/ci-failure", response_model=DefectOut, status_code=201)
def ci_failure(payload: WebhookPayload, x_api_key: str | None = Header(None), db: Session = Depends(get_db)):
    if x_api_key != settings.ci_webhook_api_key: raise HTTPException(401, "Invalid or missing API key")
    if payload.status.lower() not in {"fail", "failed", "failure", "error"}:
        raise HTTPException(422, "Webhook only accepts failing test statuses")
    match = db.scalar(select(TestCase).where(func.lower(TestCase.title) == payload.test_name.lower()))
    defect = Defect(title=f"CI failure: {payload.test_name}", description=payload.error_message,
                    severity=DefectSeverity.HIGH, status=DefectStatus.OPEN, source="CI Pipeline",
                    test_case_id=match.id if match else None)
    db.add(defect); db.commit(); db.refresh(defect); return defect
