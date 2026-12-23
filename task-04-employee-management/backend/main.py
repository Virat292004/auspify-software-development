from collections.abc import Generator
from datetime import date
import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import CheckConstraint, ForeignKey, create_engine, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Base(DeclarativeBase):
    pass


class Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


def session() -> Generator[Session, None, None]:
    with Session(engine) as connection:
        yield connection


def record(db, model, key):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, "This record could not be found.")
    return row


def save(db, field, message):
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.sqlstate not in {"23505", "23503", "23514"}:
            raise
        raise HTTPException(409, [{"loc": ["body", field], "msg": message}]) from error


def matches(column, value):
    return column.icontains(value, autoescape=True)

class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (
        CheckConstraint("code = upper(btrim(code)) AND length(code) > 0"),
        CheckConstraint("email = lower(btrim(email))"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    designation: Mapped[str]
    joined: Mapped[date]
    active: Mapped[bool] = mapped_column(default=True)


class DepartmentForm(Form):
    name: str = Field(min_length=1, max_length=80)


class EmployeeForm(Form):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    department_id: int = Field(gt=0)
    designation: str = Field(min_length=1, max_length=80)
    joined: date
    active: bool = True


@app.get("/departments")
def departments(db: Session = Depends(session)):
    return db.scalars(select(Department).order_by(Department.name)).all()


@app.post("/departments", status_code=201)
def add_department(data: DepartmentForm, db: Session = Depends(session)):
    row = Department(name=data.name)
    db.add(row)
    save(db, "name", "That department name is already in use.")
    db.refresh(row)
    return row


@app.put("/departments/{key}")
def rename_department(key: int, data: DepartmentForm, db: Session = Depends(session)):
    row = record(db, Department, key)
    row.name = data.name
    save(db, "name", "That department name is already in use.")
    db.refresh(row)
    return row


@app.delete("/departments/{key}", status_code=204)
def delete_department(key: int, db: Session = Depends(session)):
    db.delete(record(db, Department, key))
    save(db, "name", "Transfer all assigned employees, including inactive staff, before deleting this department.")


@app.get("/employees")
def employees(q: str = "", department_id: int | None = None, status: str = "",
              page: int = 1, db: Session = Depends(session)):
    page = max(1, min(page, 1_000_000))
    query = select(Employee)
    if q.strip():
        query = query.where(or_(*(matches(field, q.strip()) for field in
                                  (Employee.code, Employee.name, Employee.email))))
    if department_id is not None:
        query = query.where(Employee.department_id == department_id)
    if status in {"active", "inactive"}:
        query = query.where(Employee.active == (status == "active"))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    per_page = 10
    rows = db.scalars(query.order_by(Employee.code, Employee.id)
                      .offset((page - 1) * per_page).limit(per_page)).all()
    return {"rows": rows, "total": total, "page": page, "per_page": per_page}


@app.get("/employees/{key}")
def employee(key: int, db: Session = Depends(session)):
    return record(db, Employee, key)


def store_employee(db, row, data):
    values = data.model_dump()
    values.update(code=data.code.upper(), email=data.email.lower())
    for field, value in values.items():
        setattr(row, field, value)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        fields = {
            "employees_code_key": ("code", "That employee code is already in use."),
            "employees_email_key": ("email", "That work email is already in use."),
            "employees_department_id_fkey": ("department_id", "Choose an existing department."),
        }
        issue = fields.get(error.orig.diag.constraint_name)
        if issue is None:
            raise
        field, message = issue
        raise HTTPException(409, [{"loc": ["body", field], "msg": message}]) from error
    db.refresh(row)
    return row


@app.post("/employees", status_code=201)
def create(data: EmployeeForm, db: Session = Depends(session)):
    return store_employee(db, Employee(), data)


@app.put("/employees/{key}")
def edit(key: int, data: EmployeeForm, db: Session = Depends(session)):
    return store_employee(db, record(db, Employee, key), data)


@app.delete("/employees/{key}", status_code=204)
def delete(key: int, db: Session = Depends(session)):
    db.delete(record(db, Employee, key))
    db.commit()


@app.get("/report")
def report(db: Session = Depends(session)):
    rows = db.execute(select(
        Department.name,
        func.count(Employee.id).filter(Employee.active),
        func.count(Employee.id).filter(~Employee.active),
        func.count(Employee.id),
    ).outerjoin(Employee, Employee.department_id == Department.id)
      .group_by(Department.id, Department.name).order_by(Department.name))
    counts = [{"department": name, "active": active, "inactive": inactive, "total": total}
              for name, active, inactive, total in rows]
    totals = {key: sum(row[key] for row in counts) for key in ("active", "inactive", "total")}
    return {"rows": counts, "totals": totals}


def seed(db):
    for name in ("Engineering", "Operations", "Customer Support"):
        db.execute(insert(Department).values(name=name).on_conflict_do_nothing(index_elements=["name"]))
    engineering = db.scalar(select(Department.id).where(Department.name == "Engineering"))
    for code, name, designation, active in [
        ("ENG-104", "Leena Menon", "Backend Developer", True),
        ("ENG-107", "Rohan Shah", "QA Analyst", False),
    ]:
        db.execute(insert(Employee).values(
            code=code, name=name, designation=designation, active=active,
            email=f"{code.lower()}@company.example.com", department_id=engineering, joined=date(2025, 7, 7),
        ).on_conflict_do_nothing())
