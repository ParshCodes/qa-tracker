<div align="center">

# QA-Tracker

### A practical test-management workspace built for modern QA teams

Manage test cases, run sprint regressions, track failures, and turn CI errors into actionable defects—all from one lightweight application.

![Next.js](https://img.shields.io/badge/Next.js_14-000000?style=flat-square&logo=next.js&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white)

</div>

---

## Why I built it

QA work often gets split across spreadsheets, issue trackers, CI logs, and status reports. That makes it difficult to answer simple questions: What did we test? What failed? Is this sprint ready to ship?

I built **QA-Tracker** as a focused alternative to heavier tools such as TestRail and Jira. It keeps the complete testing workflow in one place—from writing a reusable test case to reviewing its execution history and triaging the defect created from a failure.

This is a portfolio project, but it is structured like a real application: a versioned relational database, validated imports, API authentication, automated seed data, backend tests, and a Docker-based development environment.

## Product highlights

| Area | What QA-Tracker provides |
| --- | --- |
| **Test library** | Create, edit, search, prioritize, tag, and link test cases to requirements |
| **Data portability** | Import and export CSV or XML; XML uploads are validated against an XSD before any data is saved |
| **Test execution** | Build sprint-based test runs and record Pass, Fail, Blocked, or Not Run with tester comments |
| **Traceability** | Review a test case's result history across multiple runs |
| **Defect workflow** | Create a linked defect directly from a failed execution, then triage it by severity and status |
| **QA reporting** | Monitor run coverage, pass/fail trends, and defect distribution through Recharts visualizations |
| **CI integration** | Convert automation failures into linked defects through an API-key-protected webhook |

## Dashboard preview

The seeded environment opens with enough realistic data to explore immediately: **36 test cases, 5 sprint runs, and 10 defects**. The dashboard turns those records into coverage, quality-trend, and defect-workflow views that a QA lead could use during sprint reporting.

> Add a screenshot named `docs/dashboard.png` to display it here:
>
> `![QA-Tracker dashboard](docs/dashboard.png)`

## Architecture

```mermaid
flowchart LR
    User[QA engineer] --> UI[Next.js 14<br/>Tailwind CSS + Recharts]
    UI -->|REST API| API[FastAPI]
    Pipeline[CI test pipeline] -->|X-API-Key + failure payload| API
    API --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL 16)]
    Alembic[Alembic migrations] --> DB
```

### Data model

```mermaid
erDiagram
    TEST_CASES ||--o{ EXECUTIONS : "is executed in"
    TEST_RUNS ||--o{ EXECUTIONS : contains
    TEST_CASES ||--o{ DEFECTS : "may reveal"
    EXECUTIONS ||--o| DEFECTS : "may create"
```

The key design decision is separating **test intent** from **test evidence**. A test case describes what should be verified; an execution records what actually happened in a particular run. This preserves history instead of overwriting the latest result and makes trend reporting possible.

## Technology choices

- **Next.js 14 and TypeScript** for a typed, component-based frontend
- **Tailwind CSS** for a clean and responsive interface
- **Recharts** for coverage and defect visualizations
- **FastAPI and Pydantic** for documented, validated API contracts
- **SQLAlchemy** for relational modeling and query composition
- **Alembic** for repeatable schema migrations
- **PostgreSQL 16** for durable relational storage
- **Docker Compose** for a reproducible three-service environment
- **Pytest** for backend behavior and validation tests

## Run it locally

### Prerequisites

- Docker Desktop
- Docker Compose v2, included with current Docker Desktop releases

### 1. Create the local environment file

Open PowerShell in the project directory and run:

```powershell
Copy-Item .env.example .env
```

`Copy-Item` is simply PowerShell's file-copy command. It creates `.env` from the included safe example.

### 2. Start the full stack

```powershell
docker compose up --build
```

The first startup creates the database, runs the Alembic migration, and loads the sample data automatically.

### 3. Open the application

| Service | Address |
| --- | --- |
| QA-Tracker | [http://localhost:3000](http://localhost:3000) |
| Interactive API documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Backend health check | [http://localhost:8000/health](http://localhost:8000/health) |

To stop the services, press `Ctrl+C` and run:

```powershell
docker compose down
```

To intentionally erase the local database and reload the original sample data:

```powershell
docker compose down -v
docker compose up --build
```

## Import formats

### CSV

Required columns:

```text
title,steps,expected_result,priority
```

Optional columns are `tags` and `linked_requirement`. Files must use UTF-8 encoding, and invalid rows return a clear validation message with the affected row number.

### XML

XML files are checked against the included [`test_cases.xsd`](backend/app/test_cases.xsd) before records are created. The parser disables external entity and network resolution, and malformed or schema-invalid documents are rejected with HTTP 422 details.

## CI failure webhook

The webhook models how QA-Tracker could connect to Playwright, Cypress, Selenium, or another automated test pipeline. A failing job can submit its test name and error; QA-Tracker creates an `Open`, `High`-severity defect and links it to a matching managed test case when one exists.

```bash
curl -X POST http://localhost:8000/api/webhook/ci-failure \
  -H "Content-Type: application/json" \
  -H "X-API-Key: replace-with-a-long-random-secret" \
  -d '{
    "test_name": "Checkout: verify happy path",
    "status": "failed",
    "error_message": "Expected HTTP 200 but received 500",
    "source": "nightly-e2e"
  }'
```

The API key comes from `CI_WEBHOOK_API_KEY` in `.env`. The saved defect source is normalized to `CI Pipeline`, so callers cannot impersonate manually reported defects.

## Testing

Run the backend suite from the project root:

```powershell
cd backend
python -m pytest
```

The tests cover CSV validation, XSD enforcement, webhook authentication and defect creation, and static route resolution. The Next.js frontend is validated with a production build:

```powershell
cd frontend
npm install
npm run build
```

## What I would build next

If QA-Tracker were moving toward production, my next priorities would be user authentication and role-based access, evidence attachments, audit events, paginated APIs, background processing for large imports, and optimistic concurrency to prevent testers from overwriting one another's execution updates.

---

<div align="center">

Built as a demonstration of full-stack engineering through a QA automation and test-management lens.

</div>
