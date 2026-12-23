import argparse

from sqlalchemy.orm import Session

from main import Base, engine, seed

parser = argparse.ArgumentParser(description="Manage the inventory database.")
parser.add_argument("operation", choices=["init", "seed"])
args = parser.parse_args()

if args.operation == "init":
    Base.metadata.create_all(engine)
    print("Schema ready.")
else:
    if engine.url.database != "inventory_demo":
        parser.error("Set DATABASE_URL to the inventory_demo database before seeding.")
    with Session(engine) as db:
        seed(db)
        db.commit()
    print("Demo records ready.")
