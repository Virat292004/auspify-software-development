# Task 1 — Student Management System

A college department register for managing student records, with search, department and semester filters, and a stable student identity.

## Preview

![Student Register](screenshots/01-student-register.png)

## Features

- Add, view, edit and delete student records
- Normalize roll numbers and reject duplicates in PostgreSQL
- Search by name or roll number and combine department and semester filters
- Confirm deletion and preserve search state when returning to the register

## Technology

- Frontend — React, Vite, JavaScript and CSS
- Backend — Python, FastAPI and Pydantic
- Database — PostgreSQL with SQLAlchemy and psycopg

## Local setup (Windows)

Install Python, Node.js and PostgreSQL 17 (or use Docker Desktop). Follow the [repository setup instructions](../README.md#local-setup-windows) to start PostgreSQL and create the demo and test databases.

Open PowerShell in this project's backend folder.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Set the database password in .env to your PostgreSQL password (URL-encode special characters). Save the file. Then initialize and seed the demo database.

```powershell
& .\.venv\Scripts\python.exe manage.py init
& .\.venv\Scripts\python.exe manage.py seed
& .\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8011
```

Open a second PowerShell window in this project's frontend folder.

```powershell
npm.cmd ci
Copy-Item .env.example .env
npm.cmd run dev
```

- Application: http://localhost:5173
- API documentation: http://127.0.0.1:8011/docs

Stop the frontend and backend with Ctrl+C when switching projects. Demo records are persistent and the seed command skips existing sample records.

## Implementation

The Student table uses a stable integer ID and a unique normalized roll number. FastAPI validates requests and SQLAlchemy handles PostgreSQL transactions.

## Verification

The React production build and PostgreSQL integration test passed during development. The application was also exercised in Edge and checked at a narrow mobile viewport. To repeat the backend test, use a dedicated students_test database (the tests create and remove its tables).

```powershell
$env:TEST_DATABASE_URL = 'postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5432/students_test'
& .\.venv\Scripts\python.exe -m pytest -q
```

In the frontend folder, run `npm.cmd run build`.

## Workflow screenshots

### Student register with five records and filter controls

![Student register with five records and filter controls](screenshots/01-student-register.png)

### New student detail after a successful addition

![New student detail after a successful addition](screenshots/02-student-created.png)

### Duplicate roll number rejected with an inline message

![Duplicate roll number rejected with an inline message](screenshots/03-duplicate-roll-validation.png)

### Student deletion confirmation

![Student deletion confirmation](screenshots/04-delete-confirmation.png)

### Register after the student was deleted

![Register after the student was deleted](screenshots/05-deletion-completed.png)

## Additional verified captures

### Combined search, department and semester filters

![Combined search filters](screenshots/06-combined-search-filters.png)

### New student registration form

![Add student form](screenshots/07-add-student-form.png)
