from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from settings import get_db
from src.enum_models import ExchangeStatus
from src.models.user_skills import Exchange, Skill, User

router = APIRouter(prefix="/api/stats", tags=["Statistics"])



class TopSkillItem(BaseModel):
    skill_id: int
    title: str
    category: str
    exchange_count: int


class ActiveUserItem(BaseModel):
    user_id: int
    username: str
    email: str
    full_name: Optional[str]
    exchange_count: int


class ExchangeSuccessRate(BaseModel):
    total: int
    completed: int
    rejected: int
    cancelled: int
    pending: int
    success_rate_percent: float



@router.get("/top-skills", response_model=List[TopSkillItem])
async def get_top_skills(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(
            Skill.id.label("skill_id"),
            Skill.title,
            Skill.category,
            func.count(Exchange.id).label("exchange_count"),
        )
        .outerjoin(Exchange, Exchange.skill_id == Skill.id)
        .group_by(Skill.id, Skill.title, Skill.category)
        .order_by(func.count(Exchange.id).desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    rows = result.all()
    return [
        TopSkillItem(
            skill_id=r.skill_id,
            title=r.title,
            category=r.category,
            exchange_count=r.exchange_count,
        )
        for r in rows
    ]


@router.get("/active-users", response_model=List[ActiveUserItem])
async def get_active_users(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(
            User.id.label("user_id"),
            User.username,
            User.email,
            User.full_name,
            func.count(Exchange.id).label("exchange_count"),
        )
        .outerjoin(
            Exchange,
            (Exchange.sender_id == User.id) | (Exchange.receiver_id == User.id),
        )
        .group_by(User.id, User.username, User.email, User.full_name)
        .order_by(func.count(Exchange.id).desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    rows = result.all()
    return [
        ActiveUserItem(
            user_id=r.user_id,
            username=r.username,
            email=r.email,
            full_name=r.full_name,
            exchange_count=r.exchange_count,
        )
        for r in rows
    ]


@router.get("/exchange-success-rate", response_model=ExchangeSuccessRate)
async def get_exchange_success_rate(db: AsyncSession = Depends(get_db)):
    stmt = select(
        func.count(Exchange.id).label("total"),
        func.sum(
            case((Exchange.status == ExchangeStatus.completed, 1), else_=0)
        ).label("completed"),
        func.sum(
            case((Exchange.status == ExchangeStatus.rejected, 1), else_=0)
        ).label("rejected"),
        func.sum(
            case((Exchange.status == ExchangeStatus.cancelled, 1), else_=0)
        ).label("cancelled"),
        func.sum(
            case((Exchange.status == ExchangeStatus.pending, 1), else_=0)
        ).label("pending"),
    )
    result = await db.execute(stmt)
    row = result.one()

    total = row.total or 0
    completed = int(row.completed or 0)
    rejected = int(row.rejected or 0)
    cancelled = int(row.cancelled or 0)
    pending = int(row.pending or 0)
    rate = round(completed / total * 100, 2) if total > 0 else 0.0

    return ExchangeSuccessRate(
        total=total,
        completed=completed,
        rejected=rejected,
        cancelled=cancelled,
        pending=pending,
        success_rate_percent=rate,
    )