from sqlalchemy import Column, Integer, String, Float, Date, DateTime, UniqueConstraint
from sqlalchemy.sql import func

from database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)          # e.g. "Groceries at Big Bazaar"
    amount = Column(Float, nullable=False)
    category = Column(String, nullable=False, index=True)  # e.g. "Food", "Travel"
    date = Column(Date, nullable=False, index=True)  # the date the expense occurred
    notes = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MonthlyBudget(Base):
    __tablename__ = "monthly_budgets"
    __table_args__ = (
        UniqueConstraint("year", "month", name="uq_monthly_budgets_year_month"),
    )

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    budget = Column(Float, nullable=False, default=0.0)