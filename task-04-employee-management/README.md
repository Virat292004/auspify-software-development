# Task 4 — Employee Management System

An employee directory with profile cards, department management, employee status, and department-wise headcount reports.

## Preview

![Staff Directory](screenshots/01-staff-directory.png)

## Features

- Register, view, edit and delete employee records
- Unique normalized employee codes and work email addresses
- Create and rename departments and transfer employees
- Preserve inactive employees and prevent deletion of occupied departments
- Search, filter and paginate the directory
- Export department headcounts to CSV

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
& .\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8014
```

Open a second PowerShell window in this project's frontend folder.

```powershell
npm.cmd ci
Copy-Item .env.example .env
npm.cmd run dev
```

- Application: http://localhost:5173
- API documentation: http://127.0.0.1:8014/docs

Stop the frontend and backend with Ctrl+C when switching projects. Demo records are persistent and the seed command skips existing sample records.

## Implementation

Employees reference departments through foreign keys. Stable employee IDs support transfers, the database enforces unique employee codes and email addresses, and headcount reports use a left join to include departments with zero staff.

## Verification

The React production build and PostgreSQL integration test passed during development. The application was also exercised in Edge and checked at a narrow mobile viewport. To repeat the backend test, use a dedicated employees_test database (the tests create and remove its tables).

```powershell
$env:TEST_DATABASE_URL = 'postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5432/employees_test'
& .\.venv\Scripts\python.exe -m pytest -q
```

In the frontend folder, run `npm.cmd run build`.

## Workflow screenshots

### Employee profile cards with active and inactive status

![Employee profile cards with active and inactive status](screenshots/01-staff-directory.png)

### Completed new employee registration form

![Completed new employee registration form](screenshots/02-add-employee.png)

### Saved employee details

![Saved employee details](screenshots/03-employee-profile.png)

### New department form

![New department form](screenshots/04-add-department.png)

### Department list after a successful addition

![Department list after a successful addition](screenshots/05-department-list.png)

### Active, inactive and total headcount including empty departments

![Active, inactive and total headcount including empty departments](screenshots/06-headcount-report.png)

### Department deletion confirmation

![Department deletion confirmation](screenshots/07-delete-department-confirmation.png)

### Department list after removing an empty department

![Department list after removing an empty department](screenshots/08-department-deleted.png)

### Occupied department deletion rejected

![Occupied department deletion rejected](screenshots/09-occupied-department-validation.png)

## Additional verified captures

### Employee transfer form

![Employee transfer to Quality Assurance](screenshots/10-employee-transfer-form.png)
