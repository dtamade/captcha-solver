"""用户业务 API 处理器"""

import secrets
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...auth import User, current_active_user
from ...database import get_async_session
from ...domain.models import Task, TaskStatus, Transaction, TransactionType
from ...domain.schemas import (
    TaskResponse,
    TransactionResponse,
    UserStatsResponse,
)

router = APIRouter()


@router.get("/api-key")
async def get_api_key(
    user: User = Depends(current_active_user),
) -> dict:
    """获取 API Key"""
    return {"api_key": user.api_key}


@router.post("/api-key/regenerate")
async def regenerate_api_key(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
) -> dict:
    """重新生成 API Key"""
    new_key = secrets.token_hex(32)
    user.api_key = new_key
    await session.commit()
    
    return {"api_key": new_key}


@router.get("/stats", response_model=UserStatsResponse)
async def get_user_stats(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
) -> UserStatsResponse:
    """获取用户统计信息"""
    # 任务统计
    total_tasks_result = await session.execute(
        select(func.count()).select_from(Task).where(Task.user_id == user.id)
    )
    total_tasks = total_tasks_result.scalar() or 0
    
    successful_tasks_result = await session.execute(
        select(func.count()).select_from(Task).where(
            Task.user_id == user.id,
            Task.status == TaskStatus.READY,
        )
    )
    successful_tasks = successful_tasks_result.scalar() or 0
    
    failed_tasks_result = await session.execute(
        select(func.count()).select_from(Task).where(
            Task.user_id == user.id,
            Task.status == TaskStatus.FAILED,
        )
    )
    failed_tasks = failed_tasks_result.scalar() or 0
    
    # 消费统计
    total_spent_result = await session.execute(
        select(func.sum(Task.cost)).where(
            Task.user_id == user.id,
            Task.status == TaskStatus.READY,
        )
    )
    total_spent = total_spent_result.scalar() or 0.0
    
    # 充值统计
    total_deposited_result = await session.execute(
        select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user.id,
            Transaction.type == TransactionType.DEPOSIT,
        )
    )
    total_deposited = total_deposited_result.scalar() or 0.0
    
    return UserStatsResponse(
        total_tasks=total_tasks,
        successful_tasks=successful_tasks,
        failed_tasks=failed_tasks,
        total_spent=total_spent,
        total_deposited=total_deposited,
    )


@router.get("/transactions", response_model=List[TransactionResponse])
async def get_transactions(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
    limit: int = 50,
    offset: int = 0,
) -> List[TransactionResponse]:
    """获取交易记录"""
    result = await session.execute(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    transactions = result.scalars().all()
    
    return [
        TransactionResponse(
            id=t.id,
            type=t.type,
            amount=t.amount,
            balance_after=t.balance_after,
            task_id=t.task_id,
            description=t.description,
            created_at=t.created_at,
        )
        for t in transactions
    ]
