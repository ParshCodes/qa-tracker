from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import DefectSeverity, DefectStatus, ExecutionStatus, Priority


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TestCaseIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    steps: str = Field(min_length=1)
    expected_result: str = Field(min_length=1)
    priority: Priority = Priority.MEDIUM
    tags: str = ""
    linked_requirement: str | None = None


class TestCaseOut(TestCaseIn, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class TestRunIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    sprint_name: str = Field(min_length=1, max_length=120)
    sprint_start: date
    sprint_end: date
    test_case_ids: list[int] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.sprint_end < self.sprint_start:
            raise ValueError("sprint_end must be on or after sprint_start")
        return self


class ExecutionUpdate(BaseModel):
    status: ExecutionStatus
    comment: str = ""
    create_defect: bool = False
    defect_severity: DefectSeverity = DefectSeverity.MEDIUM


class ExecutionOut(ORMModel):
    id: int
    test_run_id: int
    test_case_id: int
    status: ExecutionStatus
    comment: str
    executed_at: datetime | None
    test_case: TestCaseOut


class TestRunOut(ORMModel):
    id: int
    name: str
    sprint_name: str
    sprint_start: date
    sprint_end: date
    created_at: datetime
    executions: list[ExecutionOut] = []


class DefectIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = ""
    severity: DefectSeverity = DefectSeverity.MEDIUM
    status: DefectStatus = DefectStatus.OPEN
    source: str = "Manual"
    test_case_id: int | None = None
    execution_id: int | None = None


class DefectPatch(BaseModel):
    title: str | None = None
    description: str | None = None
    severity: DefectSeverity | None = None
    status: DefectStatus | None = None


class DefectOut(DefectIn, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class WebhookPayload(BaseModel):
    test_name: str = Field(min_length=1)
    status: str = Field(min_length=1)
    error_message: str = ""
    source: str = "CI Pipeline"

