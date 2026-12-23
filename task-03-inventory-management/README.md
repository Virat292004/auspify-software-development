# Task 3 — Inventory Management System

A stock management tool for computer accessories with current balances, low-stock alerts, movement history and CSV reporting.

## Preview

![Stockroom](screenshots/01-stock-register.png)

## Features

- Manage products and unique SKUs
- Record opening stock, receipts and issues
- Search products and filter by category or stock status
- Prevent negative stock with an atomic conditional update
- Archive products while keeping movement history
- Generate date-filtered stock and movement reports and CSV exports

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
& .\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8013
```

Open a second PowerShell window in this project's frontend folder.

```powershell
npm.cmd ci
Copy-Item .env.example .env
npm.cmd run dev
```

- Application: http://localhost:5173
- API documentation: http://127.0.0.1:8013/docs

Stop the frontend and backend with Ctrl+C when switching projects. Demo records are persistent and the seed command skips existing sample records.

## Implementation

Products store current stock and movements store each receipt or issue. A conditional SQL update checks sufficient stock and saves the ledger entry in the same transaction. The PostgreSQL integration test verifies that competing requests for the last unit cannot both succeed.

## Verification

The React production build and PostgreSQL integration test passed during development. The application was also exercised in Edge and checked at a narrow mobile viewport. To repeat the backend test, use a dedicated inventory_test database (the tests create and remove its tables).

```powershell
$env:TEST_DATABASE_URL = 'postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5432/inventory_test'
& .\.venv\Scripts\python.exe -m pytest -q
```

In the frontend folder, run `npm.cmd run build`.

## Workflow screenshots

### Stock register with reorder and out-of-stock indicators

![Stock register with reorder and out-of-stock indicators](screenshots/01-stock-register.png)

### Successful receipt reflected in the stock balance

![Successful receipt reflected in the stock balance](screenshots/02-receipt-recorded.png)

### Stock issue rejected when quantity exceeds availability

![Stock issue rejected when quantity exceeds availability](screenshots/03-insufficient-stock-validation.png)

### Successful stock issue reflected in the current balance

![Successful stock issue reflected in the current balance](screenshots/04-issue-recorded.png)

### Movement history and as-of-date balances with CSV export

![Movement history and as-of-date balances with CSV export](screenshots/05-movement-history-and-stock-report.png)

## Additional verified captures

### Stock receipt entry

![Receive stock form](screenshots/06-receive-stock-form.png)

[Download the actual inventory CSV export](screenshots/inventory-report.csv).
