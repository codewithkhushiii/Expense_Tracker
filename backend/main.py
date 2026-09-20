from datetime import date
from typing import List, Optional

import json

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

import models
import schemas
import crud
from database import engine, get_db
from agent import answer_question, stream_answer

# Create all tables on startup (fine for SQLite / small projects;
# use Alembic migrations for anything production-grade)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Expense Tracker API",
    description="Record daily expenses, view monthly summaries, and see category-wise spending.",
    version="1.0.0",
)

# Allow a frontend (React, etc.) running on a different origin to call this API.
# Tighten allow_origins to your actual frontend URL(s) in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Expense Tracker API is running"}


@app.post("/agent/chat", response_model=schemas.AgentChatResponse, tags=["Agent"])
def agent_chat(request: schemas.AgentChatRequest):
    """Answer a question with read-only, database-grounded spending analysis."""
    try:
        return schemas.AgentChatResponse(
            answer=answer_question(request.question, request.thread_id)
        )
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="The expense assistant could not complete the request.",
        ) from error


@app.post("/agent/chat/stream", tags=["Agent"])
def agent_chat_stream(request: schemas.AgentChatRequest):
    """Stream a database-grounded assistant answer as Server-Sent Events."""
    def events():
        for event in stream_answer(request.question, request.thread_id):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# Expense CRUD
# ---------------------------------------------------------------------------

@app.post(
    "/expenses/",
    response_model=schemas.ExpenseOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Expenses"],
)
def create_expense(expense: schemas.ExpenseCreate, db: Session = Depends(get_db)):
    """Record a new daily expense."""
    return crud.create_expense(db, expense)


@app.get("/expenses/", response_model=List[schemas.ExpenseOut], tags=["Expenses"])
def list_expenses(
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    start_date: Optional[date] = Query(default=None, description="Filter: expenses on/after this date"),
    end_date: Optional[date] = Query(default=None, description="Filter: expenses on/before this date"),
    db: Session = Depends(get_db),
):
    """List expenses, optionally filtered by category and/or date range."""
    return crud.get_expenses(db, skip, limit, category, start_date, end_date)


@app.get("/expenses/{expense_id}", response_model=schemas.ExpenseOut, tags=["Expenses"])
def get_expense(expense_id: int, db: Session = Depends(get_db)):
    db_expense = crud.get_expense(db, expense_id)
    if not db_expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return db_expense


@app.put("/expenses/{expense_id}", response_model=schemas.ExpenseOut, tags=["Expenses"])
def update_expense(
    expense_id: int, expense_update: schemas.ExpenseUpdate, db: Session = Depends(get_db)
):
    db_expense = crud.update_expense(db, expense_id, expense_update)
    if not db_expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return db_expense


@app.delete("/expenses/{expense_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Expenses"])
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_expense(db, expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Expense not found")
    return None


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------

@app.get("/summary/monthly", response_model=schemas.MonthlySummary, tags=["Summary"])
def monthly_summary(
    year: int = Query(..., ge=2000, le=2100, examples=[2026]),
    month: int = Query(..., ge=1, le=12, examples=[7]),
    db: Session = Depends(get_db),
):
    """Total spend, expense count, and category breakdown for a given month."""
    return crud.get_monthly_summary(db, year, month)


@app.get("/summary/category", response_model=schemas.CategorySummary, tags=["Summary"])
def category_summary(
    start_date: Optional[date] = Query(default=None, description="Optional range start"),
    end_date: Optional[date] = Query(default=None, description="Optional range end"),
    db: Session = Depends(get_db),
):
    """Category-wise spending breakdown, optionally restricted to a date range."""
    return crud.get_category_summary(db, start_date, end_date)


@app.get("/categories/", response_model=List[str], tags=["Summary"])
def list_categories(db: Session = Depends(get_db)):
    """All distinct categories that have at least one recorded expense."""
    return crud.get_distinct_categories(db)


@app.post("/budget/", tags=["Summary"])
def set_budget(budget: schemas.BudgetCreate, db: Session = Depends(get_db)):
    """Set or update the total budget for a specific month."""
    return crud.set_monthly_budget(db, budget)