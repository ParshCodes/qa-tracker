import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Priority(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class ExecutionStatus(str, enum.Enum):
    PASS = "Pass"
    FAIL = "Fail"
    BLOCKED = "Blocked"
    NOT_RUN = "Not Run"


class DefectSeverity(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class DefectStatus(str, enum.Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    RETEST = "Retest"
    CLOSED = "Closed"


class TestCase(Base):
    __tablename__ = "test_cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    steps: Mapped[str] = mapped_column(Text)
    expected_result: Mapped[str] = mapped_column(Text)
    priority: Mapped[Priority] = mapped_column(Enum(Priority), default=Priority.MEDIUM)
    tags: Mapped[str] = mapped_column(String(500), default="")
    linked_requirement: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    executions: Mapped[list["Execution"]] = relationship(back_populates="test_case", cascade="all, delete-orphan")
    defects: Mapped[list["Defect"]] = relationship(back_populates="test_case")


class TestRun(Base):
    __tablename__ = "test_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    sprint_name: Mapped[str] = mapped_column(String(120), index=True)
    sprint_start: Mapped[date] = mapped_column(Date)
    sprint_end: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    executions: Mapped[list["Execution"]] = relationship(back_populates="test_run", cascade="all, delete-orphan")


class Execution(Base):
    __tablename__ = "executions"
    __table_args__ = (UniqueConstraint("test_run_id", "test_case_id", name="uq_run_case"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    test_run_id: Mapped[int] = mapped_column(ForeignKey("test_runs.id", ondelete="CASCADE"), index=True)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id", ondelete="CASCADE"), index=True)
    status: Mapped[ExecutionStatus] = mapped_column(Enum(ExecutionStatus), default=ExecutionStatus.NOT_RUN)
    comment: Mapped[str] = mapped_column(Text, default="")
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    test_run: Mapped[TestRun] = relationship(back_populates="executions")
    test_case: Mapped[TestCase] = relationship(back_populates="executions")
    defect: Mapped["Defect | None"] = relationship(back_populates="execution", uselist=False)


class Defect(Base):
    __tablename__ = "defects"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[DefectSeverity] = mapped_column(Enum(DefectSeverity), index=True)
    status: Mapped[DefectStatus] = mapped_column(Enum(DefectStatus), default=DefectStatus.OPEN, index=True)
    source: Mapped[str] = mapped_column(String(120), default="Manual")
    test_case_id: Mapped[int | None] = mapped_column(ForeignKey("test_cases.id", ondelete="SET NULL"), index=True)
    execution_id: Mapped[int | None] = mapped_column(ForeignKey("executions.id", ondelete="SET NULL"), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    test_case: Mapped[TestCase | None] = relationship(back_populates="defects")
    execution: Mapped[Execution | None] = relationship(back_populates="defect")

