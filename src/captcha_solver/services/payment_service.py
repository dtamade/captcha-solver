"""支付服务 - Stripe 集成"""

import uuid
from datetime import datetime, timedelta, timezone

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.users import User
from ..config import settings
from ..domain.models import Payment, PaymentStatus, Transaction, TransactionType


class PaymentService:
    """支付服务"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self._stripe = None

    def _get_stripe(self):
        """懒加载 Stripe SDK"""
        if self._stripe is None:
            if not settings.stripe_api_key:
                raise ValueError("Stripe API key not configured")
            
            import stripe
            stripe.api_key = settings.stripe_api_key
            self._stripe = stripe
        
        return self._stripe

    def calculate_bonus(self, amount: float) -> float:
        """计算充值赠送金额"""
        # 充值阶梯赠送
        if amount >= 100:
            return amount * 0.10  # 10% 赠送
        elif amount >= 50:
            return amount * 0.05  # 5% 赠送
        elif amount >= 20:
            return amount * 0.02  # 2% 赠送
        return 0.0

    async def create_payment(
        self,
        user: User,
        amount: float,
        payment_method: str = "stripe",
    ) -> Payment:
        """创建充值订单"""
        bonus = self.calculate_bonus(amount)
        
        payment = Payment(
            id=str(uuid.uuid4()),
            user_id=user.id,
            amount=amount,
            bonus_amount=bonus,
            payment_method=payment_method,
            status=PaymentStatus.PENDING,
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).replace(tzinfo=None),
        )
        
        # 创建 Stripe Checkout Session
        if payment_method == "stripe":
            stripe = self._get_stripe()
            
            try:
                session = stripe.checkout.Session.create(
                    payment_method_types=["card"],
                    line_items=[
                        {
                            "price_data": {
                                "currency": "usd",
                                "product_data": {
                                    "name": "Captcha Solver Credit",
                                    "description": f"${amount:.2f} + ${bonus:.2f} bonus",
                                },
                                "unit_amount": int(amount * 100),  # Stripe 使用分为单位
                            },
                            "quantity": 1,
                        }
                    ],
                    mode="payment",
                    success_url=f"https://example.com/payment/success?session_id={{CHECKOUT_SESSION_ID}}",
                    cancel_url=f"https://example.com/payment/cancel",
                    metadata={
                        "payment_id": payment.id,
                        "user_id": str(user.id),
                    },
                )
                
                payment.external_payment_id = session.id
                payment.payment_url = session.url
                
            except Exception as e:
                logger.exception(f"Stripe session creation failed: {e}")
                raise
        
        self.session.add(payment)
        await self.session.commit()
        await self.session.refresh(payment)
        
        return payment

    async def get_payment(self, payment_id: str, user: User) -> Payment | None:
        """获取充值记录"""
        result = await self.session.execute(
            select(Payment).where(
                Payment.id == payment_id,
                Payment.user_id == user.id,
            )
        )
        return result.scalar_one_or_none()

    async def complete_payment(self, payment: Payment) -> None:
        """完成充值 (Webhook 回调调用)"""
        if payment.status != PaymentStatus.PENDING:
            logger.warning(f"Payment {payment.id} already processed")
            return
        
        # 更新支付状态
        payment.status = PaymentStatus.COMPLETED
        payment.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # 增加用户余额
        user = await self.session.get(User, payment.user_id)
        if user:
            total_amount = payment.amount + payment.bonus_amount
            user.balance += total_amount
            
            # 记录交易
            transaction = Transaction(
                user_id=user.id,
                type=TransactionType.DEPOSIT,
                amount=total_amount,
                balance_after=user.balance,
                description=f"Deposit ${payment.amount:.2f} + ${payment.bonus_amount:.2f} bonus",
            )
            self.session.add(transaction)
        
        await self.session.commit()
        logger.info(f"Payment {payment.id} completed, user {payment.user_id} credited")

    async def fail_payment(self, payment: Payment, reason: str = "") -> None:
        """标记支付失败"""
        payment.status = PaymentStatus.FAILED
        payment.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.session.commit()
        logger.info(f"Payment {payment.id} failed: {reason}")

    async def handle_stripe_webhook(
        self,
        payload: bytes,
        signature: str,
    ) -> bool:
        """处理 Stripe Webhook"""
        try:
            stripe = self._get_stripe()
        except ValueError as e:
            logger.error(f"Stripe not configured: {e}")
            return False
        
        try:
            event = stripe.Webhook.construct_event(
                payload,
                signature,
                settings.stripe_webhook_secret,
            )
        except Exception as e:
            logger.error(f"Stripe webhook verification failed: {e}")
            return False
        
        # 处理事件
        if event["type"] == "checkout.session.completed":
            session = event["data"]["object"]
            payment_id = session.get("metadata", {}).get("payment_id")
            
            if payment_id:
                result = await self.session.execute(
                    select(Payment).where(Payment.id == payment_id)
                )
                payment = result.scalar_one_or_none()
                
                if payment:
                    await self.complete_payment(payment)
                    return True
        
        elif event["type"] == "checkout.session.expired":
            session = event["data"]["object"]
            payment_id = session.get("metadata", {}).get("payment_id")
            
            if payment_id:
                result = await self.session.execute(
                    select(Payment).where(Payment.id == payment_id)
                )
                payment = result.scalar_one_or_none()
                
                if payment:
                    await self.fail_payment(payment, "Session expired")
                    return True
        
        return True


async def get_payment_service(session: AsyncSession) -> PaymentService:
    """获取支付服务实例"""
    return PaymentService(session)
