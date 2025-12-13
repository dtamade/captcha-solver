"""充值 API 处理器"""

from typing import List

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...auth import User, current_active_user
from ...database import get_async_session
from ...domain.models import Payment
from ...domain.schemas import (
    CreatePaymentRequest,
    CreatePaymentResponse,
    PaymentStatusResponse,
)
from ...services.payment_service import PaymentService

router = APIRouter()


@router.post("/create", response_model=CreatePaymentResponse)
async def create_payment(
    request: CreatePaymentRequest,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
) -> CreatePaymentResponse:
    """创建充值订单"""
    try:
        service = PaymentService(session)
        payment = await service.create_payment(
            user=user,
            amount=request.amount,
            payment_method=request.payment_method,
        )
        
        return CreatePaymentResponse(
            payment_id=payment.id,
            payment_url=payment.payment_url or "",
            amount=payment.amount,
            bonus_amount=payment.bonus_amount,
            expires_at=payment.expires_at,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Payment creation failed")


@router.get("/status/{payment_id}", response_model=PaymentStatusResponse)
async def get_payment_status(
    payment_id: str,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
) -> PaymentStatusResponse:
    """查询充值状态"""
    service = PaymentService(session)
    payment = await service.get_payment(payment_id, user)
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    return PaymentStatusResponse(
        payment_id=payment.id,
        status=payment.status,
        amount=payment.amount,
        bonus_amount=payment.bonus_amount,
        created_at=payment.created_at,
        completed_at=payment.completed_at,
    )


@router.get("/history", response_model=List[PaymentStatusResponse])
async def get_payment_history(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
    limit: int = 20,
    offset: int = 0,
) -> List[PaymentStatusResponse]:
    """获取充值历史"""
    result = await session.execute(
        select(Payment)
        .where(Payment.user_id == user.id)
        .order_by(Payment.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    payments = result.scalars().all()
    
    return [
        PaymentStatusResponse(
            payment_id=p.id,
            status=p.status,
            amount=p.amount,
            bonus_amount=p.bonus_amount,
            created_at=p.created_at,
            completed_at=p.completed_at,
        )
        for p in payments
    ]


@router.get("/methods")
async def get_payment_methods() -> dict:
    """获取可用支付方式"""
    return {
        "methods": [
            {"id": "stripe", "name": "Credit Card", "enabled": True},
            {"id": "paypal", "name": "PayPal", "enabled": False},
            {"id": "crypto", "name": "Cryptocurrency", "enabled": False},
        ],
        "bonus_tiers": [
            {"min_amount": 20, "bonus_percent": 2},
            {"min_amount": 50, "bonus_percent": 5},
            {"min_amount": 100, "bonus_percent": 10},
        ],
    }


@router.post("/webhook/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="Stripe-Signature"),
    session: AsyncSession = Depends(get_async_session),
) -> dict:
    """Stripe Webhook 回调"""
    if not stripe_signature:
        raise HTTPException(status_code=400, detail="Missing signature")
    
    payload = await request.body()
    
    service = PaymentService(session)
    success = await service.handle_stripe_webhook(payload, stripe_signature)
    
    if not success:
        raise HTTPException(status_code=400, detail="Webhook processing failed")
    
    return {"status": "ok"}


@router.post("/test-deposit")
async def test_deposit(
    amount: float = 10.0,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session),
) -> dict:
    """
    测试用充值端点 (仅开发模式)
    
    直接给用户增加余额，不经过支付流程。
    """
    from ...config import settings
    from ...domain.models import Transaction, TransactionType
    
    if not settings.debug:
        raise HTTPException(status_code=403, detail="Test deposit only available in debug mode")
    
    if amount <= 0 or amount > 1000:
        raise HTTPException(status_code=400, detail="Amount must be between 0 and 1000")
    
    # 直接增加余额
    user.balance += amount
    
    # 记录交易
    transaction = Transaction(
        user_id=user.id,
        type=TransactionType.DEPOSIT,
        amount=amount,
        balance_after=user.balance,
        description=f"Test deposit ${amount:.2f}",
    )
    session.add(transaction)
    await session.commit()
    
    return {
        "status": "ok",
        "amount": amount,
        "new_balance": user.balance,
    }
