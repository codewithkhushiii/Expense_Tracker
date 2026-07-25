import calendar
from datetime import date
from typing import Optional, List

from sqlalchemy import func, extract
from sqlalchemy.orm import Session

import models
import schemas


def create_expense(db: Session, expense: schemas.ExpenseCreate) -> models.Expense:
    db_expense = models.Expense(**expense.model_dump())
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    return db_expense


def get_expense(db: Session, expense_id: int) -> Optional[models.Expense]:
    return db.query(models.Expense).filter(models.Expense.id == expense_id).first()


def get_expenses(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[models.Expense]:
    query = db.query(models.Expense)

    if category:
        query = query.filter(models.Expense.category.ilike(category))
    if start_date:
        query = query.filter(models.Expense.date >= start_date)
    if end_date:
        query = query.filter(models.Expense.date <= end_date)

    return (
        query.order_by(models.Expense.date.desc(), models.Expense.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_expense(
    db: Session, expense_id: int, expense_update: schemas.ExpenseUpdate
) -> Optional[models.Expense]:
    db_expense = get_expense(db, expense_id)
    if not db_expense:
        return None

    update_data = expense_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_expense, field, value)

    db.commit()
    db.refresh(db_expense)
    return db_expense


def delete_expense(db: Session, expense_id: int) -> bool:
    db_expense = get_expense(db, expense_id)
    if not db_expense:
        return False
    db.delete(db_expense)
    db.commit()
    return True


def _category_breakdown(db: Session, base_query) -> List[schemas.CategoryTotal]:
    """Given a base query filtered by date range, return per-category totals."""
    rows = (
        base_query.with_entities(
            models.Expense.category,
            func.sum(models.Expense.amount).label("total"),
            func.count(models.Expense.id).label("count"),
        )
        .group_by(models.Expense.category)
        .order_by(func.sum(models.Expense.amount).desc())
        .all()
    )

    grand_total = sum(r.total for r in rows) or 1  # avoid divide-by-zero

    return [
        schemas.CategoryTotal(
            category=r.category,
            total_amount=round(r.total, 2),
            expense_count=r.count,
            percentage=round((r.total / grand_total) * 100, 2),
        )
        for r in rows
    ]


def get_monthly_summary(db: Session, year: int, month: int) -> schemas.MonthlySummary:
    last_day = calendar.monthrange(year, month)[1]
    start = date(year, month, 1)
    end = date(year, month, last_day)

    base_query = db.query(models.Expense).filter(
        models.Expense.date >= start, models.Expense.date <= end
    )

    total_amount = base_query.with_entities(func.sum(models.Expense.amount)).scalar() or 0.0
    expense_count = base_query.with_entities(func.count(models.Expense.id)).scalar() or 0
    average = round(total_amount / expense_count, 2) if expense_count else 0.0

    return schemas.MonthlySummary(
        year=year,
        month=month,
        total_amount=round(total_amount, 2),
        expense_count=expense_count,
        average_per_expense=average,
        category_breakdown=_category_breakdown(db, base_query),
    )


def get_category_summary(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> schemas.CategorySummary:
    base_query = db.query(models.Expense)
    if start_date:
        base_query = base_query.filter(models.Expense.date >= start_date)
    if end_date:
        base_query = base_query.filter(models.Expense.date <= end_date)

    breakdown = _category_breakdown(db, base_query)
    total = round(sum(c.total_amount for c in breakdown), 2)

    return schemas.CategorySummary(total_amount=total, categories=breakdown)


def get_distinct_categories(db: Session) -> List[str]:
    rows = db.query(models.Expense.category).distinct().all()
    return sorted({r[0] for r in rows})


# 1. Add this new function to set/update a budget:
def set_monthly_budget(db: Session, budget_in: schemas.BudgetCreate) -> models.MonthlyBudget:
    # Check if a budget already exists for this year/month
    db_budget = db.query(models.MonthlyBudget).filter(
        models.MonthlyBudget.year == budget_in.year,
        models.MonthlyBudget.month == budget_in.month
    ).first()
    
    if db_budget:
        db_budget.budget = budget_in.budget
    else:
        db_budget = models.MonthlyBudget(**budget_in.model_dump())
        db.add(db_budget)
        
    db.commit()
    db.refresh(db_budget)
    return db_budget

# 2. Replace your existing get_monthly_summary function with this:
def get_monthly_summary(db: Session, year: int, month: int) -> schemas.MonthlySummary:
    last_day = calendar.monthrange(year, month)[1]
    start = date(year, month, 1)
    end = date(year, month, last_day)

    base_query = db.query(models.Expense).filter(
        models.Expense.date >= start, models.Expense.date <= end
    )

    total_amount = base_query.with_entities(func.sum(models.Expense.amount)).scalar() or 0.0
    expense_count = base_query.with_entities(func.count(models.Expense.id)).scalar() or 0
    average = round(total_amount / expense_count, 2) if expense_count else 0.0

    # Fetch budget for this month
    db_budget = db.query(models.MonthlyBudget).filter(
        models.MonthlyBudget.year == year,
        models.MonthlyBudget.month == month
    ).first()
    
    budget_val = db_budget.budget if db_budget else 0.0
    remaining = budget_val - total_amount
    
    
    

    return schemas.MonthlySummary(
        year=year,
        month=month,
        total_amount=round(total_amount, 2),
        expense_count=expense_count,
        average_per_expense=average,
        budget=round(budget_val, 2),
        remaining_budget=round(remaining, 2),
        category_breakdown=_category_breakdown(db, base_query),
    )