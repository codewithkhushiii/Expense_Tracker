from datetime import date as Date, datetime as DateTime
from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict


class ExpenseBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    amount: float = Field(..., gt=0)
    category: str = Field(..., min_length=1, max_length=50)
    date: Date = Field(...)
    notes: Optional[str] = Field(None, max_length=500)


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    amount: Optional[float] = Field(None, gt=0)
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    date: Optional[Date] = None
    notes: Optional[str] = Field(None, max_length=500)


class ExpenseOut(ExpenseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: DateTime


class CategoryTotal(BaseModel):
    category: str
    total_amount: float
    expense_count: int
    percentage: float


class MonthlySummary(BaseModel):
    year: int
    month: int
    total_amount: float
    expense_count: int
    average_per_expense: float
    category_breakdown: List[CategoryTotal]


class CategorySummary(BaseModel):
    total_amount: float
    categories: List[CategoryTotal]
    
# Add this new schema for incoming budget requests
class BudgetCreate(BaseModel):
    year: int
    month: int
    budget: float = Field(..., gt=0)

# Replace your existing MonthlySummary schema with this updated one:
class MonthlySummary(BaseModel):
    year: int
    month: int
    total_amount: float
    expense_count: int
    average_per_expense: float
    budget: float               # NEW
    remaining_budget: float     # NEW
    category_breakdown: List[CategoryTotal]