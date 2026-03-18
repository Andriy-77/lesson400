from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from settings import get_db
from src.enum_models import ExchangeStatus
from src.models.user_skills import Exchange

router = APIRouter(prefix="/api/exchanges", tags=["Exchanges"])



class ExchangeCreate(BaseModel):
    sender_id: int
    receiver_id: int
    skill_id: int
    message: Optional[str] = None
    hours_proposed: int = 1


class ExchangeUpdate(BaseModel):
    status: ExchangeStatus


class ExchangeResponse(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    skill_id: int
    message: Optional[str]
    status: ExchangeStatus
    hours_proposed: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)



@router.get("/", response_model=List[ExchangeResponse])
async def list_exchanges(
    from_date: Optional[datetime] = Query(
        None,
        description="Від дати (ISO 8601). Приклад: 2024-01-01T00:00:00",
    ),
    to_date: Optional[datetime] = Query(
        None,
        description="До дати (ISO 8601). Приклад: 2024-12-31T23:59:59",
    ),
    status: Optional[ExchangeStatus] = Query(
        None,
        description="Статус: pending | accepted | rejected | completed | cancelled",
    ),
    user_id: Optional[int] = Query(
        None,
        description="ID користувача — шукає де він sender або receiver",
    ),
    sort: str = Query(
        "desc",
        pattern="^(asc|desc)$",
        description="Сортування за created_at: asc або desc",
    ),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(Exchange)

    if from_date:
        query = query.where(Exchange.created_at >= from_date)
    if to_date:
        query = query.where(Exchange.created_at <= to_date)
    if status:
        query = query.where(Exchange.status == status)
    if user_id:
        query = query.where(
            (Exchange.sender_id == user_id) | (Exchange.receiver_id == user_id)
        )

    if sort == "asc":
        query = query.order_by(Exchange.created_at.asc())
    else:
        query = query.order_by(Exchange.created_at.desc())

    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{exchange_id}", response_model=ExchangeResponse)
async def get_exchange(exchange_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Exchange).where(Exchange.id == exchange_id))
    exchange = result.scalar_one_or_none()
    if not exchange:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exchange з ID {exchange_id} не знайдено",
        )
    return exchange


@router.post("/", response_model=ExchangeResponse, status_code=201)
async def create_exchange(data: ExchangeCreate, db: AsyncSession = Depends(get_db)):
    exchange = Exchange(**data.model_dump())
    db.add(exchange)
    await db.commit()
    await db.refresh(exchange)
    return exchange


@router.patch("/{exchange_id}/status", response_model=ExchangeResponse)
async def update_exchange_status(
    exchange_id: int,
    data: ExchangeUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Exchange).where(Exchange.id == exchange_id))
    exchange = result.scalar_one_or_none()
    if not exchange:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exchange з ID {exchange_id} не знайдено",
        )
    exchange.status = data.status
    await db.commit()
    await db.refresh(exchange)
    return exchange


@router.delete("/{exchange_id}", status_code=204)
async def delete_exchange(exchange_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Exchange).where(Exchange.id == exchange_id))
    exchange = result.scalar_one_or_none()
    if not exchange:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Exchange з ID {exchange_id} не знайдено",
        )
    await db.delete(exchange)
    await db.commit()