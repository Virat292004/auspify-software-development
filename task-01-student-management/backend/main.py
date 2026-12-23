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

class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("roll = upper(btrim(roll)) AND length(roll) > 0"),
        CheckConstraint("semester BETWEEN 1 AND 8"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    roll: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    email: Mapped[str]
    department: Mapped[str]
    semester: Mapped[int]
    enrolled: Mapped[date]


class StudentForm(Form):
    roll: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    department: str = Field(min_length=1, max_length=80)
    semester: int = Field(ge=1, le=8)
    enrolled: date

    @field_validator("roll", mode="before")
    @classmethod
    def normalize_roll(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


@app.get("/students")
def students(q: str = "", department: str = "", semester: int | None = None,
             db: Session = Depends(session)):
    query = select(Student)
    if q.strip():
        query = query.where(or_(matches(Student.roll, q.strip()), matches(Student.name, q.strip())))
    if department:
        query = query.where(Student.department == department)
    if semester is not None:
        query = query.where(Student.semester == semester)
    return db.scalars(query.order_by(Student.roll, Student.id)).all()


@app.get("/departments")
def departments(db: Session = Depends(session)):
    return db.scalars(select(Student.department).distinct().order_by(Student.department)).all()


@app.get("/students/{key}")
def student(key: int, db: Session = Depends(session)):
    return record(db, Student, key)


@app.post("/students", status_code=201)
def create(data: StudentForm, db: Session = Depends(session)):
    row = Student(**data.model_dump())
    db.add(row)
    save(db, "roll", "That roll number already belongs to a student.")
    db.refresh(row)
    return row


@app.put("/students/{key}")
def edit(key: int, data: StudentForm, db: Session = Depends(session)):
    row = record(db, Student, key)
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    save(db, "roll", "That roll number already belongs to a student.")
    db.refresh(row)
    return row


@app.delete("/students/{key}", status_code=204)
def delete(key: int, db: Session = Depends(session)):
    db.delete(record(db, Student, key))
    db.commit()


def seed(db):
    for roll, name, department, semester in [
        ("CSE024", "Mira Rao", "Computer Science", 4),
        ("ECE017", "Kabir Sen", "Electronics", 2),
        ("CSE031", "Anika Das", "Computer Science", 6),
    ]:
        db.execute(insert(Student).values(
            roll=roll, name=name, department=department, semester=semester,
            email=f"{roll.lower()}@college.example.com", enrolled=date(2025, 8, 4),
        ).on_conflict_do_nothing(index_elements=["roll"]))
