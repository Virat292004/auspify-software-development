# Auspify Technologies | Software Development Internship

**Intern:** Virat

Four independently runnable full-stack projects developed for the four-week software development internship. Each project has source code, a database initializer and demo seed command, a dependency manifest, an integration test, local setup instructions and screenshots captured during the application walkthrough.

## Projects

| Task | Project | Features |
| --- | --- | --- |
| 1 | [Student Management System](task-01-student-management/README.md) | Student records, CRUD, search, filters, duplicate validation |
| 3 | [Inventory Management System](task-03-inventory-management/README.md) | Stock movements, reorder alerts, transaction safety, reports |
| 4 | [Employee Management System](task-04-employee-management/README.md) | Employee profiles, departments, transfers, headcount reporting |
| 5 | [Online Examination System](task-05-online-examination/README.md) | Login, timed tests, automated results, exam administration |

## Application previews

| Student Register | Stockroom |
| --- | --- |
| ![Student register](task-01-student-management/screenshots/01-student-register.png) | ![Stockroom](task-03-inventory-management/screenshots/01-stock-register.png) |
| **Staff Directory** | **ExamDesk** |
| ![Staff directory](task-04-employee-management/screenshots/01-staff-directory.png) | ![ExamDesk student dashboard](task-05-online-examination/screenshots/02-student-dashboard.png) |

## Technology stack

React and Vite, plain CSS, JavaScript, Python, FastAPI, Pydantic, SQLAlchemy, PostgreSQL, psycopg and pytest.

## Local setup (Windows)

Install Python 3.12, Node.js, and PostgreSQL 17 or Docker Desktop. If PostgreSQL is installed natively, create the four demo databases and four dedicated test databases using PostgreSQL's createdb command.

For Docker Desktop, start the application, then run the following commands in PowerShell. Replace YOUR_PASSWORD with your chosen local password. The first block creates a new PostgreSQL container and persistent volume. If you already have the internship's PostgreSQL container, start that container instead, and create only any missing databases.

```powershell
docker run --name auspify-postgres -e POSTGRES_PASSWORD=YOUR_PASSWORD -p 127.0.0.1:5432:5432 -v auspify-postgres-data:/var/lib/postgresql/data -d postgres:17
docker exec auspify-postgres pg_isready -U postgres
```

Wait until PostgreSQL is accepting connections, then create the databases:

```powershell
docker exec auspify-postgres createdb -U postgres students_demo
docker exec auspify-postgres createdb -U postgres inventory_demo
docker exec auspify-postgres createdb -U postgres employees_demo
docker exec auspify-postgres createdb -U postgres exams_demo
docker exec auspify-postgres createdb -U postgres students_test
docker exec auspify-postgres createdb -U postgres inventory_test
docker exec auspify-postgres createdb -U postgres employees_test
docker exec auspify-postgres createdb -U postgres exams_test
```

On subsequent runs, use `docker start auspify-postgres`. Follow each project's linked README for backend and frontend installation and startup commands.

| Project | Frontend | API |
| --- | --- | --- |
| Task 1 | http://localhost:5173 | http://127.0.0.1:8011/docs |
| Task 3 | http://localhost:5173 | http://127.0.0.1:8013/docs |
| Task 4 | http://localhost:5173 | http://127.0.0.1:8014/docs |
| Task 5 | http://localhost:5175 | http://127.0.0.1:8005/docs |

Tasks 1, 3 and 4 share frontend port 5173. Stop the previous frontend before switching. Task 5 uses its own frontend port.

## Testing and documentation

Each project includes a dedicated PostgreSQL integration test and a React production build command. The development tests and browser workflow checks passed. See each README for details and additional labelled workflow screenshots.

## Final submission

This repository contains application source code, setup instructions, dependency manifests, tests and feature screenshots for all four selected tasks. Local environment files and dependencies are excluded. The seed commands create fictional demonstration records.
