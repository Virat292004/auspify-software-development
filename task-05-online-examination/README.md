# Task 5 — Online Examination System

An examination portal with separate student and administrator roles, timed multiple-choice assessments, automated scoring, and performance reporting.

## Preview

![ExamDesk student dashboard during the internship walkthrough](screenshots/02-student-dashboard.png)

## Features

- Student registration, password login and administrator role separation
- Timed assessments, question navigation and saved answers
- Server-side deadline enforcement and automatic scoring
- Result history and answer explanations
- Create draft examinations, edit questions, and publish tests
- Search performance reports and export CSV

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
& .\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8005
```

Open a second PowerShell window in this project's frontend folder.

```powershell
npm.cmd ci
Copy-Item .env.example .env
npm.cmd run dev
```

- Application: http://localhost:5175
- API documentation: http://127.0.0.1:8005/docs

Stop the frontend and backend with Ctrl+C when switching projects. Demo records are persistent and the seed command skips existing sample records.

## Implementation

The four PostgreSQL tables store users, login sessions, examinations and attempts. Passwords use scrypt with random salts and stored session tokens are hashed. Attempt updates lock the row so the server can enforce submission deadlines and compute results consistently. Answer keys are withheld until submission.

## Verification

The React production build and PostgreSQL integration test passed during development. The application was also exercised in Edge and checked at a narrow mobile viewport. To repeat the backend test, use a dedicated exams_test database (the tests create and remove its tables).

```powershell
$env:TEST_DATABASE_URL = 'postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5432/exams_test'
& .\.venv\Scripts\python.exe -m pytest -q
```

In the frontend folder, run `npm.cmd run build`.

## Demo sign-in

Choose Student or Administrator on the login screen to populate the local sample credentials, or register a fictional student.
The student demo account is student@examdesk.example.com (StudentDemo123!), and the administrator demo account is admin@examdesk.example.com (AdminDemo123!).

Take an available exam, submit it, review the score, sign out and use the administrator account to create a draft test and publish it. Open Performance reports to see submissions and export results.

## Workflow screenshots

### Student workspace and available assessments

![Student workspace and available assessments](screenshots/02-student-dashboard.png)

### Exam navigation, saved answers and countdown timer

![Exam navigation, saved answers and countdown timer](screenshots/03-timed-examination.png)

### Automatic score and answer review showing 100%

![Automatic score and answer review showing 100%](screenshots/04-automatic-result.png)

### Student score history and performance summaries

![Student score history and performance summaries](screenshots/05-student-performance.png)

### Administrator examination creation form

![Administrator examination creation form](screenshots/06-create-examination.png)

### Options, correct answer and explanation configuration

![Options, correct answer and explanation configuration](screenshots/07-question-authoring.png)

### Draft exam ready for publication

![Draft exam ready for publication](screenshots/08-draft-examination.png)

### Examination library after publishing the new exam

![Examination library after publishing the new exam](screenshots/09-published-examination.png)

### Administrator candidate results and CSV export

![Administrator candidate results and CSV export](screenshots/10-performance-report.png)

## Additional verified captures

### Login screen with the corrected 4/5 example score

![Login screen with the corrected 4/5 example score](screenshots/01-login.png)

### Test submission confirmation

![Confirmation before submitting a test](screenshots/11-submission-confirmation.png)
