from datetime import date as Date, datetime as DateTime
from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict, field_validator


class ExpenseBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=1, max_length=200)
    amount: float = Field(..., gt=0, allow_inf_nan=False)
    category: str = Field(..., min_length=1, max_length=50)
    date: Date = Field(...)
    notes: Optional[str] = Field(None, max_length=500)


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    amount: Optional[float] = Field(None, gt=0, allow_inf_nan=False)
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    date: Optional[Date] = None
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("title", "amount", "category", "date", mode="before")
    @classmethod
    def reject_null_for_required_fields(cls, value):
        if value is None:
            raise ValueError("field cannot be null")
        return value


class ExpenseOut(ExpenseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: DateTime


class CategoryTotal(BaseModel):
    category: str
    total_amount: float
    expense_count: int
    percentage: float


class CategorySummary(BaseModel):
    total_amount: float
    categories: List[CategoryTotal]


class BudgetCreate(BaseModel):
    year: int = Field(..., ge=2000, le=2100)
    month: int = Field(..., ge=1, le=12)
    budget: float = Field(..., gt=0, allow_inf_nan=False)


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    year: int
    month: int
    budget: float


class MonthlySummary(BaseModel):
    year: int
    month: int
    total_amount: float
    expense_count: int
    average_per_expense: float
    budget: float
    remaining_budget: float
    category_breakdown: List[CategoryTotal]


class AgentChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(..., min_length=1, max_length=2000)
    thread_id: str = Field(default="api", min_length=1, max_length=100)


class AgentChatResponse(BaseModel):
    answer: str