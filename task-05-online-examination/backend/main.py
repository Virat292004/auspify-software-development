from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import secrets

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.types import DateTime, JSON

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
app = FastAPI(title="ExamDesk")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5175", "http://127.0.0.1:5175"],
                   allow_methods=["*"], allow_headers=["*"])
bearer = HTTPBearer(auto_error=False)


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(default="student")


class LoginSession(Base):
    __tablename__ = "login_sessions"
    digest: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Exam(Base):
    __tablename__ = "exams"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    subject: Mapped[str]
    description: Mapped[str]
    minutes: Mapped[int]
    published: Mapped[bool] = mapped_column(default=False)
    questions: Mapped[list] = mapped_column(JSON)


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (UniqueConstraint("user_id", "exam_id"), CheckConstraint("score >= 0 AND score <= total"))
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"))
    started: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    submitted: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    score: Mapped[int] = mapped_column(default=0)
    total: Mapped[int]


def session():
    with Session(engine) as db:
        yield db


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    return salt + ":" + digest.hex()


def digest_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(session)):
    if not credentials:
        raise HTTPException(401, "Sign in to continue.")
    login = db.get(LoginSession, digest_token(credentials.credentials))
    if not login or login.expires <= now():
        raise HTTPException(401, "Your session has expired. Sign in again.")
    return db.get(User, login.user_id)


def admin(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required.")
    return user


def student(user: User = Depends(current_user)):
    if user.role != "student":
        raise HTTPException(403, "Student access required.")
    return user


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    name: str = Field(min_length=2, max_length=100)


def public_user(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def issue_login(db, user):
    token = secrets.token_urlsafe(32)
    db.add(LoginSession(digest=digest_token(token), user_id=user.id, expires=now() + timedelta(hours=8)))
    db.commit()
    return {"token": token, "user": public_user(user)}


@app.post("/auth/register", status_code=201)
def register(data: Registration, db: Session = Depends(session)):
    from sqlalchemy.exc import IntegrityError
    if not data.name.strip():
        raise HTTPException(422, "Enter your name.")
    user = User(name=data.name.strip(), email=data.email.lower(), password_hash=password_hash(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This email is already registered.")
    return issue_login(db, user)


@app.post("/auth/login")
def login(data: Credentials, db: Session = Depends(session)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    # Perform a password derivation even when the account is unknown.
    salt = user.password_hash.split(":")[0] if user else "00" * 16
    candidate = password_hash(data.password, salt)
    if not user or not hmac.compare_digest(candidate, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect.")
    return issue_login(db, user)


@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return public_user(user)


@app.post("/auth/logout", status_code=204)
def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(session)):
    if credentials:
        login = db.get(LoginSession, digest_token(credentials.credentials))
        if login:
            db.delete(login)
            db.commit()


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    prompt: str = Field(min_length=3, max_length=500)
    options: list[str] = Field(min_length=4, max_length=4)
    correct: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def unique_options(self):
        self.options = [option.strip() for option in self.options]
        if any(not option or len(option) > 300 for option in self.options) or len(set(self.options)) != 4:
            raise ValueError("Provide four distinct, non-empty choices.")
        return self


class ExamForm(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=100)
    subject: str = Field(min_length=2, max_length=60)
    description: str = Field(min_length=3, max_length=500)
    minutes: int = Field(ge=1, le=180)
    questions: list[Question] = Field(min_length=1, max_length=50)


def exam_info(e):
    return {"id": e.id, "title": e.title, "subject": e.subject, "description": e.description,
            "minutes": e.minutes, "count": len(e.questions), "published": e.published}


def get_exam(db, key):
    exam = db.get(Exam, key)
    if not exam:
        raise HTTPException(404, "Exam unavailable.")
    return exam


def finalize(attempt, exam):
    if attempt.submitted is None:
        attempt.score = sum(attempt.answers.get(str(i)) == q["correct"] for i, q in enumerate(exam.questions))
        attempt.submitted = min(now(), attempt.deadline)


def attempt_info(a, exam):
    return {"id": a.id, "exam": exam_info(exam), "started": a.started, "deadline": a.deadline,
            "submitted": a.submitted, "score": a.score if a.submitted else None, "total": a.total,
            "answered": len(a.answers)}


def locked_attempt(db, key, user):
    attempt = db.scalar(select(Attempt).where(Attempt.id == key, Attempt.user_id == user.id).with_for_update())
    if not attempt:
        raise HTTPException(404, "Attempt unavailable.")
    exam = get_exam(db, attempt.exam_id)
    if not attempt.submitted and now() >= attempt.deadline:
        finalize(attempt, exam)
    return attempt, exam


@app.get("/exams")
def exams(user: User = Depends(student), db: Session = Depends(session)):
    rows = db.scalars(select(Exam).where(Exam.published).order_by(Exam.id)).all()
    attempts = {a.exam_id: a for a in db.scalars(
        select(Attempt).where(Attempt.user_id == user.id).order_by(Attempt.id).with_for_update()
    ).all()}
    response = []
    for exam in rows:
        attempt = attempts.get(exam.id)
        if attempt and not attempt.submitted and now() >= attempt.deadline:
            finalize(attempt, exam)
        response.append({**exam_info(exam), "attempt": attempt_info(attempt, exam) if attempt else None})
    db.commit()
    return response


@app.post("/exams/{key}/start")
def start(key: int, user: User = Depends(student), db: Session = Depends(session)):
    # Lock the exam to serialize starts and publication changes.
    exam = db.scalar(select(Exam).where(Exam.id == key, Exam.published).with_for_update())
    if not exam:
        raise HTTPException(404, "Exam unavailable.")
    attempt = db.scalar(select(Attempt).where(Attempt.exam_id == key, Attempt.user_id == user.id).with_for_update())
    if not attempt:
        started = now()
        attempt = Attempt(user_id=user.id, exam_id=key, started=started,
                          deadline=started + timedelta(minutes=exam.minutes), total=len(exam.questions), answers={})
        db.add(attempt)
    elif not attempt.submitted and now() >= attempt.deadline:
        finalize(attempt, exam)
    db.commit()
    return attempt_info(attempt, exam)


@app.get("/attempts/{key}")
def attempt_detail(key: int, user: User = Depends(student), db: Session = Depends(session)):
    attempt, exam = locked_attempt(db, key, user)
    db.commit()
    response = {**attempt_info(attempt, exam), "answers": attempt.answers, "server_time": now()}
    if attempt.submitted:
        response["questions"] = exam.questions
    else:
        # Never expose the answer key or explanation while an exam is in progress.
        response["questions"] = [{"prompt": q["prompt"], "options": q["options"]} for q in exam.questions]
    return response


class Answer(BaseModel):
    index: int = Field(ge=0)
    choice: int = Field(ge=0, le=3)


@app.put("/attempts/{key}/answer")
def answer(key: int, data: Answer, user: User = Depends(student), db: Session = Depends(session)):
    attempt, exam = locked_attempt(db, key, user)
    if attempt.submitted:
        db.commit()
        raise HTTPException(409, "This test has ended.")
    if data.index >= attempt.total:
        raise HTTPException(422, "Question unavailable.")
    attempt.answers = {**attempt.answers, str(data.index): data.choice}
    db.commit()
    return {"answered": len(attempt.answers)}


@app.post("/attempts/{key}/submit")
def submit(key: int, user: User = Depends(student), db: Session = Depends(session)):
    attempt, exam = locked_attempt(db, key, user)
    finalize(attempt, exam)
    db.commit()
    return attempt_info(attempt, exam)


@app.get("/results")
def results(user: User = Depends(student), db: Session = Depends(session)):
    attempts = db.scalars(select(Attempt).where(Attempt.user_id == user.id).order_by(Attempt.started.desc()).with_for_update()).all()
    rows = []
    for attempt in attempts:
        exam = get_exam(db, attempt.exam_id)
        if not attempt.submitted and now() >= attempt.deadline:
            finalize(attempt, exam)
        if attempt.submitted:
            rows.append(attempt_info(attempt, exam))
    db.commit()
    return rows


@app.get("/admin/exams")
def admin_exams(user: User = Depends(admin), db: Session = Depends(session)):
    return [{**exam_info(e), "questions": e.questions} for e in db.scalars(select(Exam).order_by(Exam.id))]


@app.post("/admin/exams", status_code=201)
def create_exam(data: ExamForm, user: User = Depends(admin), db: Session = Depends(session)):
    exam = Exam(**data.model_dump())
    db.add(exam)
    db.commit()
    return exam_info(exam)


@app.put("/admin/exams/{key}")
def edit_exam(key: int, data: ExamForm, user: User = Depends(admin), db: Session = Depends(session)):
    exam = db.scalar(select(Exam).where(Exam.id == key).with_for_update())
    if not exam:
        raise HTTPException(404, "Exam unavailable.")
    if exam.published:
        raise HTTPException(409, "Published exams are locked to preserve assessment integrity.")
    for field, value in data.model_dump().items():
        setattr(exam, field, value)
    db.commit()
    return exam_info(exam)


@app.post("/admin/exams/{key}/publish")
def publish(key: int, user: User = Depends(admin), db: Session = Depends(session)):
    exam = db.scalar(select(Exam).where(Exam.id == key).with_for_update())
    if not exam:
        raise HTTPException(404, "Exam unavailable.")
    exam.published = True
    db.commit()
    return exam_info(exam)


@app.get("/admin/report")
def report(user: User = Depends(admin), db: Session = Depends(session)):
    rows = db.execute(select(Attempt, Exam, User).join(Exam, Attempt.exam_id == Exam.id)
                      .join(User, Attempt.user_id == User.id).order_by(Attempt.started.desc()).with_for_update(of=Attempt))
    report_rows = []
    for attempt, exam, candidate in rows:
        if not attempt.submitted and now() >= attempt.deadline:
            finalize(attempt, exam)
        report_rows.append({**attempt_info(attempt, exam), "student": candidate.name, "email": candidate.email})
    db.commit()
    return report_rows
