from collections.abc import Generator
from datetime import date
import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import CheckConstraint, ForeignKey, case, create_engine, func, or_, select, update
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

class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("stock >= 0 AND reorder >= 0"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    category: Mapped[str]
    unit: Mapped[str]
    reorder: Mapped[int]
    stock: Mapped[int] = mapped_column(default=0)
    archived: Mapped[bool] = mapped_column(default=False)


class Movement(Base):
    __tablename__ = "movements"
    __table_args__ = (CheckConstraint("quantity > 0 AND kind IN ('opening', 'receipt', 'issue')"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    kind: Mapped[str]
    quantity: Mapped[int]
    day: Mapped[date]
    note: Mapped[str]


class ProductForm(Form):
    sku: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=80)
    unit: str = Field(min_length=1, max_length=25)
    reorder: int = Field(ge=0, le=1_000_000)


class NewProduct(ProductForm):
    opening: int = Field(default=0, ge=0, le=1_000_000)


class MovementForm(Form):
    quantity: int = Field(gt=0, le=1_000_000)
    day: date
    note: str = Field(min_length=1, max_length=200)

    @field_validator("day")
    @classmethod
    def no_future_movements(cls, value):
        if value > date.today():
            raise ValueError("Use today or an earlier date.")
        return value


@app.get("/products")
def products(q: str = "", category: str = "", status: str = "", db: Session = Depends(session)):
    query = select(Product)
    if q.strip():
        query = query.where(or_(matches(Product.sku, q.strip()), matches(Product.name, q.strip())))
    if category:
        query = query.where(Product.category == category)
    if status == "archived":
        query = query.where(Product.archived)
    else:
        query = query.where(~Product.archived)
        if status == "low":
            query = query.where(Product.stock <= Product.reorder)
        if status == "healthy":
            query = query.where(Product.stock > Product.reorder)
    return db.scalars(query.order_by(Product.sku)).all()


@app.get("/categories")
def categories(db: Session = Depends(session)):
    return db.scalars(select(Product.category).distinct().order_by(Product.category)).all()


@app.get("/products/{key}")
def product(key: int, db: Session = Depends(session)):
    return record(db, Product, key)


@app.post("/products", status_code=201)
def create(data: NewProduct, db: Session = Depends(session)):
    values = data.model_dump(exclude={"opening"})
    values["sku"] = data.sku.upper()
    row = Product(**values, stock=data.opening)
    db.add(row)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        if error.orig.sqlstate != "23505":
            raise
        raise HTTPException(409, [{"loc": ["body", "sku"], "msg": "That SKU is already in use."}]) from error
    if data.opening:
        db.add(Movement(product_id=row.id, kind="opening", quantity=data.opening,
                        day=date.today(), note="Opening stock"))
    db.commit()
    db.refresh(row)
    return row


@app.put("/products/{key}")
def edit(key: int, data: ProductForm, db: Session = Depends(session)):
    row = record(db, Product, key)
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    row.sku = data.sku.upper()
    save(db, "sku", "That SKU is already in use.")
    db.refresh(row)
    return row


@app.post("/products/{key}/archive", status_code=204)
def archive(key: int, db: Session = Depends(session)):
    record(db, Product, key).archived = True
    db.commit()


@app.post("/products/{key}/movements/{kind}", status_code=204)
def move(key: int, kind: str, data: MovementForm, db: Session = Depends(session)):
    if kind not in {"receipt", "issue"}:
        raise HTTPException(404, "Unknown movement type.")
    record(db, Product, key)
    query = update(Product).where(Product.id == key, ~Product.archived)
    delta = data.quantity
    if kind == "issue":
        # PostgreSQL rechecks this predicate after a competing update commits.
        query = query.where(Product.stock >= data.quantity)
        delta = -delta
    changed = db.execute(query.values(stock=Product.stock + delta).returning(Product.id)).scalar_one_or_none()
    if changed is None:
        raise HTTPException(409, "The product is archived or there is insufficient stock.")
    db.add(Movement(product_id=key, kind=kind, **data.model_dump()))
    db.commit()


@app.get("/report")
def report(start: date | None = None, end: date | None = None, db: Session = Depends(session)):
    end = end or date.today()
    if start and start > end:
        raise HTTPException(422, "The start date must be on or before the end date.")
    db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
    query = (select(Movement, Product.sku, Product.name)
             .join(Product, Product.id == Movement.product_id)
             .where(Movement.day <= end).order_by(Movement.day.desc(), Movement.id.desc()))
    if start:
        query = query.where(Movement.day >= start)
    ledger = select(
        Movement.product_id,
        func.sum(case((Movement.kind == "issue", -Movement.quantity), else_=Movement.quantity)).label("balance"),
    ).where(Movement.day <= end).group_by(Movement.product_id).subquery()
    rows = db.execute(select(Product, func.coalesce(ledger.c.balance, 0))
                      .outerjoin(ledger, Product.id == ledger.c.product_id).order_by(Product.sku))
    stock = [{"sku": p.sku, "name": p.name, "balance": balance, "unit": p.unit}
             for p, balance in rows]
    movements = [{"id": movement.id, "day": movement.day, "sku": sku, "name": name,
                  "kind": movement.kind, "quantity": movement.quantity, "note": movement.note}
                 for movement, sku, name in db.execute(query)]
    return {"end": end, "stock": stock, "movements": movements}


def seed(db):
    for sku, name, category, quantity in [
        ("CBL-USB-C", "Braided USB-C cable", "Cables", 14),
        ("MA-PAD", "Desk mouse pad", "Desk accessories", 2),
        ("HUB-4P", "Four-port USB hub", "Adapters", 0),
    ]:
        key = db.execute(insert(Product).values(
            sku=sku, name=name, category=category, unit="pcs", reorder=3, stock=quantity,
        ).on_conflict_do_nothing(index_elements=["sku"]).returning(Product.id)).scalar_one_or_none()
        if key is not None and quantity:
            db.add(Movement(product_id=key, kind="opening", quantity=quantity,
                            day=date.today(), note="Demo opening stock"))
