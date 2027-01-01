import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from sqlalchemy import ForeignKey, JSON, LargeBinary, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///expenses.db"))
OPEN = ("received", "failed", "review")  # not yet saved as expenses

def now():
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass

class Submission(Base):
    __tablename__ = "submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    technician: Mapped[str] = mapped_column(index=True)
    text: Mapped[str] = mapped_column(default="")
    status: Mapped[str] = mapped_column(default="received")
    error: Mapped[str | None]
    draft: Mapped[dict | None] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=now)
    attachments: Mapped[list["Attachment"]] = relationship(lazy="selectin")
    expenses: Mapped[list["Expense"]] = relationship(lazy="selectin", back_populates="submission")

class Attachment(Base):
    __tablename__ = "attachments"
    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id"))
    media_type: Mapped[str]
    data: Mapped[bytes] = mapped_column(LargeBinary)

class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id"))
    amount_cents: Mapped[int]  # integers avoid rounding errors with money
    currency: Mapped[str]
    category: Mapped[str]
    description: Mapped[str]
    submission: Mapped[Submission] = relationship(lazy="joined", back_populates="expenses")

Base.metadata.create_all(engine)

def session():
    return Session(engine, expire_on_commit=False)

def recent(technician, limit=10):
    query = select(Submission).where(Submission.technician == technician)
    with session() as s:
        rows = s.scalars(query.order_by(Submission.id.desc()).limit(limit)).all()
    return rows[::-1]

def add_message(technician, text, images):
    """Store the raw message BEFORE calling the model, so nothing is ever lost."""
    query = select(Submission).where(
        Submission.technician == technician, Submission.status.in_(OPEN))
    with session() as s, s.begin():
        sub = s.scalars(query).first()
        if not sub:
            sub = Submission(technician=technician, text="")
            s.add(sub)
        sub.text = "\n".join(t for t in (sub.text, text) if t)
        sub.attachments.extend(Attachment(media_type=m, data=d) for m, d in images)
        sub.status, sub.error = "received", None
    return sub.id
