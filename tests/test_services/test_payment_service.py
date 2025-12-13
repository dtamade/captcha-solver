"""支付服务测试 - 完整 CRUD 操作"""

import pytest
import uuid
from datetime import datetime, UTC
from unittest.mock import patch, MagicMock

from captcha_solver.services.payment_service import PaymentService
from captcha_solver.domain.models import Payment, PaymentStatus, Transaction, TransactionType


# ===== Create 测试 =====

@pytest.mark.asyncio
async def test_create_payment_success(test_session, test_user):
    """测试创建支付订单（非 Stripe 方式）"""
    service = PaymentService(test_session)
    
    # 使用非 stripe 方式避免 API 调用
    payment = await service.create_payment(
        user=test_user,
        amount=50.0,
        payment_method="manual",  # 手动方式
    )
    
    assert payment.id is not None
    assert payment.user_id == test_user.id
    assert payment.amount == 50.0
    assert payment.status == PaymentStatus.PENDING
    assert payment.payment_method == "manual"


@pytest.mark.asyncio
async def test_create_payment_with_bonus(test_session, test_user):
    """测试充值赠送计算"""
    service = PaymentService(test_session)
    
    # 充值 $100 应该有 10% 赠送
    payment = await service.create_payment(
        user=test_user,
        amount=100.0,
        payment_method="manual",
    )
    
    assert payment.bonus_amount == 10.0  # 10% of 100


@pytest.mark.asyncio
async def test_create_payment_bonus_tiers(test_session, test_user):
    """测试不同充值金额的赠送阶梯"""
    service = PaymentService(test_session)
    
    # $20 -> 2%
    assert service.calculate_bonus(20) == 0.4
    
    # $50 -> 5%
    assert service.calculate_bonus(50) == 2.5
    
    # $100 -> 10%
    assert service.calculate_bonus(100) == 10.0
    
    # $10 -> 0%
    assert service.calculate_bonus(10) == 0.0


# ===== Read 测试 =====

@pytest.mark.asyncio
async def test_get_payment_success(test_session, test_user, test_payment):
    """测试获取支付记录"""
    service = PaymentService(test_session)
    
    payment = await service.get_payment(test_payment.id, test_user)
    
    assert payment is not None
    assert payment.id == test_payment.id
    assert payment.user_id == test_user.id


@pytest.mark.asyncio
async def test_get_payment_not_found(test_session, test_user):
    """测试获取不存在的支付记录"""
    service = PaymentService(test_session)
    
    payment = await service.get_payment("non-existent-id", test_user)
    
    assert payment is None


@pytest.mark.asyncio
async def test_get_payment_wrong_user(test_session, test_user, test_payment):
    """测试获取其他用户的支付记录"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    
    other_user = User(
        email="other_payment@example.com",
        hashed_password="$2b$12$test_hash",
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(other_user)
    await test_session.commit()
    
    service = PaymentService(test_session)
    
    # 其他用户获取不到这个支付记录
    payment = await service.get_payment(test_payment.id, other_user)
    
    assert payment is None


# ===== Update 测试 =====

@pytest.mark.asyncio
async def test_complete_payment_success(test_session, test_user, test_payment):
    """测试完成支付"""
    initial_balance = test_user.balance
    service = PaymentService(test_session)
    
    await service.complete_payment(test_payment)
    
    await test_session.refresh(test_payment)
    await test_session.refresh(test_user)
    
    assert test_payment.status == PaymentStatus.COMPLETED
    assert test_payment.completed_at is not None
    
    # 检查余额增加 (amount + bonus)
    expected_increase = test_payment.amount + test_payment.bonus_amount
    assert test_user.balance == initial_balance + expected_increase


@pytest.mark.asyncio
async def test_complete_payment_creates_transaction(test_session, test_user, test_payment):
    """测试完成支付创建交易记录"""
    service = PaymentService(test_session)
    
    await service.complete_payment(test_payment)
    
    # 查询充值交易
    from sqlalchemy import select
    result = await test_session.execute(
        select(Transaction).where(
            Transaction.user_id == test_user.id,
            Transaction.type == TransactionType.DEPOSIT,
        )
    )
    transaction = result.scalar_one_or_none()
    
    assert transaction is not None
    assert transaction.amount == test_payment.amount + test_payment.bonus_amount


@pytest.mark.asyncio
async def test_complete_payment_already_completed(test_session, test_user, test_payment):
    """测试重复完成支付（应该忽略）"""
    service = PaymentService(test_session)
    
    # 先完成一次
    await service.complete_payment(test_payment)
    
    await test_session.refresh(test_user)
    balance_after_first = test_user.balance
    
    # 再次完成（应该被忽略）
    await service.complete_payment(test_payment)
    
    await test_session.refresh(test_user)
    
    # 余额不应该再次增加
    assert test_user.balance == balance_after_first


@pytest.mark.asyncio
async def test_fail_payment(test_session, test_user, test_payment):
    """测试标记支付失败"""
    service = PaymentService(test_session)
    
    await service.fail_payment(test_payment, "User cancelled")
    
    await test_session.refresh(test_payment)
    
    assert test_payment.status == PaymentStatus.FAILED
    assert test_payment.completed_at is not None


# ===== Webhook 测试 =====

@pytest.mark.asyncio
async def test_stripe_webhook_no_api_key(test_session):
    """测试 Stripe Webhook 未配置 API Key"""
    service = PaymentService(test_session)
    
    result = await service.handle_stripe_webhook(
        payload=b"{}",
        signature="test-signature",
    )
    
    # 应该返回 False 因为没有配置 API Key
    assert result is False


@pytest.mark.asyncio
async def test_stripe_webhook_invalid_signature(test_session):
    """测试 Stripe Webhook 无效签名"""
    service = PaymentService(test_session)
    
    # Mock Stripe 配置
    with patch.object(service, '_get_stripe') as mock_get_stripe:
        mock_stripe = MagicMock()
        mock_stripe.Webhook.construct_event.side_effect = Exception("Invalid signature")
        mock_get_stripe.return_value = mock_stripe
        
        result = await service.handle_stripe_webhook(
            payload=b"{}",
            signature="invalid-signature",
        )
        
        assert result is False


@pytest.mark.asyncio
async def test_stripe_webhook_checkout_completed(test_session, test_user, test_payment):
    """测试 Stripe Webhook checkout.session.completed 事件"""
    service = PaymentService(test_session)
    
    mock_event = {
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {
                    "payment_id": test_payment.id,
                },
            },
        },
    }
    
    with patch.object(service, '_get_stripe') as mock_get_stripe:
        mock_stripe = MagicMock()
        mock_stripe.Webhook.construct_event.return_value = mock_event
        mock_get_stripe.return_value = mock_stripe
        
        result = await service.handle_stripe_webhook(
            payload=b"{}",
            signature="valid-signature",
        )
        
        assert result is True
        
        await test_session.refresh(test_payment)
        assert test_payment.status == PaymentStatus.COMPLETED


@pytest.mark.asyncio
async def test_stripe_webhook_session_expired(test_session, test_user, test_payment):
    """测试 Stripe Webhook checkout.session.expired 事件"""
    service = PaymentService(test_session)
    
    mock_event = {
        "type": "checkout.session.expired",
        "data": {
            "object": {
                "metadata": {
                    "payment_id": test_payment.id,
                },
            },
        },
    }
    
    with patch.object(service, '_get_stripe') as mock_get_stripe:
        mock_stripe = MagicMock()
        mock_stripe.Webhook.construct_event.return_value = mock_event
        mock_get_stripe.return_value = mock_stripe
        
        result = await service.handle_stripe_webhook(
            payload=b"{}",
            signature="valid-signature",
        )
        
        assert result is True
        
        await test_session.refresh(test_payment)
        assert test_payment.status == PaymentStatus.FAILED
