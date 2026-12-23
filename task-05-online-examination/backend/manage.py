import argparse
from sqlalchemy import select
from sqlalchemy.orm import Session
from main import Base, engine, User, Exam, password_hash

parser = argparse.ArgumentParser()
parser.add_argument("command", choices=["init", "seed"])
args = parser.parse_args()

def question(prompt, options, correct, explanation):
    return dict(prompt=prompt, options=options, correct=correct, explanation=explanation)

exams = [
    dict(title="Python Foundations", subject="Programming", description="Check your understanding of Python data types, functions and control flow.", minutes=12, questions=[
        question("Which type stores an ordered, mutable collection?", ["Tuple", "List", "Set", "String"], 1, "Lists are ordered and allow modification."),
        question("What does len([4, 8, 12]) return?", ["12", "24", "3", "4"], 2, "len returns the number of items."),
        question("Which keyword defines a Python function?", ["func", "def", "function", "lambda"], 1, "def introduces a named function."),
        question("What is the result of 17 % 5?", ["3", "2", "5", "0"], 1, "The remainder after dividing 17 by 5 is 2."),
        question("Which keyword handles an exception?", ["catch", "error", "except", "handle"], 2, "except handles exceptions raised in a try block."),
    ]),
    dict(title="Database Essentials", subject="Databases", description="Practice relational models, SQL queries and transaction fundamentals.", minutes=15, questions=[
        question("Which SQL clause filters rows?", ["ORDER BY", "WHERE", "GROUP BY", "SELECT"], 1, "WHERE applies conditions before grouping."),
        question("What uniquely identifies a row?", ["Foreign key", "Primary key", "View", "Index name"], 1, "A primary key uniquely identifies each row."),
        question("Which statement saves a transaction?", ["ROLLBACK", "SELECT", "COMMIT", "DROP"], 2, "COMMIT makes transaction changes durable."),
        question("Which join keeps all rows from the left table?", ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "RIGHT JOIN"], 1, "LEFT JOIN retains unmatched left rows."),
    ]),
    dict(title="Web & API Basics", subject="Web development", description="Review HTTP methods, client-server communication and REST conventions.", minutes=10, questions=[
        question("Which HTTP method retrieves a resource?", ["POST", "DELETE", "GET", "PATCH"], 2, "GET retrieves a representation of a resource."),
        question("Which status indicates a resource was created?", ["200", "201", "404", "500"], 1, "201 Created indicates successful resource creation."),
        question("What does JSON represent?", ["A database engine", "A markup stylesheet", "A network cable", "A structured data format"], 3, "JSON represents structured data as text."),
        question("Which status means authentication is required?", ["401", "403", "201", "204"], 0, "401 indicates missing or invalid authentication."),
    ]),
]

if args.command == "init":
    Base.metadata.create_all(engine)
    print("Schema ready.")
else:
    if engine.url.database != "exams_demo":
        parser.error("Seeding is permitted only in exams_demo.")
    with Session(engine) as db:
        for name, email, password, role in [
            ("Aarav Mehta", "student@examdesk.example.com", "StudentDemo123!", "student"),
            ("Exam Coordinator", "admin@examdesk.example.com", "AdminDemo123!", "admin"),
        ]:
            if not db.scalar(select(User).where(User.email == email)):
                db.add(User(name=name, email=email, password_hash=password_hash(password), role=role))
        for data in exams:
            if not db.scalar(select(Exam).where(Exam.title == data["title"])):
                db.add(Exam(**data, published=True))
        db.commit()
    print("Demo records ready.")
