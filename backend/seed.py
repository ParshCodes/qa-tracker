from datetime import date, datetime, timedelta, timezone
from sqlalchemy import func, select
from app.database import SessionLocal
from app.models import (Defect, DefectSeverity, DefectStatus, Execution, ExecutionStatus,
                        Priority, TestCase, TestRun)

AREAS = ["Authentication", "Checkout", "Search", "Profile", "Orders", "Admin"]
SCENARIOS = ["happy path", "invalid input", "boundary values", "permission check", "mobile layout", "timeout recovery"]

def seed():
    db = SessionLocal()
    try:
        if db.scalar(select(func.count(TestCase.id))):
            print("Database already contains data; seed skipped."); return
        cases = []
        priorities = list(Priority)
        for i in range(36):
            area, scenario = AREAS[i % len(AREAS)], SCENARIOS[(i // len(AREAS)) % len(SCENARIOS)]
            cases.append(TestCase(title=f"{area}: verify {scenario}", steps=f"1. Open {area.lower()} screen\n2. Exercise {scenario}\n3. Submit",
                expected_result=f"The {area.lower()} workflow handles {scenario} correctly", priority=priorities[i % 4],
                tags=f"{area.lower()},regression", linked_requirement=f"REQ-{100 + i}"))
        db.add_all(cases); db.flush()
        runs = []
        for r in range(5):
            start = date.today() - timedelta(days=(4-r)*14)
            run = TestRun(name=f"Sprint {20+r} Regression", sprint_name=f"Sprint {20+r}", sprint_start=start, sprint_end=start+timedelta(days=13))
            chosen = cases[:20+r*4]
            for i, tc in enumerate(chosen):
                status = [ExecutionStatus.PASS, ExecutionStatus.PASS, ExecutionStatus.FAIL, ExecutionStatus.BLOCKED][(i+r) % 4]
                if i > 15+r*2: status = ExecutionStatus.NOT_RUN
                run.executions.append(Execution(test_case=tc, status=status, comment="Seeded execution result",
                    executed_at=None if status == ExecutionStatus.NOT_RUN else datetime.now(timezone.utc)-timedelta(days=(4-r)*14)))
            runs.append(run)
        db.add_all(runs); db.flush()
        statuses = list(DefectStatus); severities = list(DefectSeverity)
        failed = [e for run in runs for e in run.executions if e.status == ExecutionStatus.FAIL][:10]
        db.add_all([Defect(title=f"Unexpected behavior in {e.test_case.title}", description="Observed result differs from expected result.",
            severity=severities[i % 4], status=statuses[i % 4], source="Test Execution", test_case=e.test_case, execution=e)
            for i, e in enumerate(failed)])
        db.commit(); print(f"Seeded {len(cases)} test cases, {len(runs)} runs, and {len(failed)} defects.")
    finally: db.close()

if __name__ == "__main__": seed()

