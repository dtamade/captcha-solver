"""任务服务测试 - 完整 CRUD 操作"""

import pytest
import uuid
from datetime import datetime, UTC

from captcha_solver.services.task_service import TaskService
from captcha_solver.domain.models import Task, TaskType, TaskStatus, Transaction, TransactionType
from captcha_solver.domain.errors import InvalidTaskTypeError, TaskNotFoundError, ZeroBalanceError


# ===== Create 测试 =====

@pytest.mark.asyncio
async def test_create_task_success(test_session, test_user):
    """测试创建任务成功"""
    service = TaskService(test_session)
    
    task = await service.create_task(
        user=test_user,
        task_data={
            "type": "RecaptchaV2Task",
            "websiteURL": "https://example.com",
            "websiteKey": "6Le-test-key",
        },
    )
    
    assert task.id is not None
    assert task.user_id == test_user.id
    assert task.type == TaskType.RECAPTCHA_V2
    assert task.website_url == "https://example.com"
    assert task.website_key == "6Le-test-key"
    assert task.status == TaskStatus.PENDING
    assert task.is_invisible is False


@pytest.mark.asyncio
async def test_create_task_invisible(test_session, test_user):
    """测试创建隐形验证码任务"""
    service = TaskService(test_session)
    
    task = await service.create_task(
        user=test_user,
        task_data={
            "type": "RecaptchaV2TaskInvisible",
            "websiteURL": "https://example.com",
            "websiteKey": "6Le-test-key",
        },
    )
    
    assert task.is_invisible is True
    assert task.type == TaskType.RECAPTCHA_V2_INVISIBLE


@pytest.mark.asyncio
async def test_create_task_invalid_type(test_session, test_user):
    """测试创建无效类型任务"""
    service = TaskService(test_session)
    
    with pytest.raises(InvalidTaskTypeError):
        await service.create_task(
            user=test_user,
            task_data={
                "type": "InvalidTaskType",
                "websiteURL": "https://example.com",
                "websiteKey": "test-key",
            },
        )


@pytest.mark.asyncio
async def test_create_task_zero_balance(test_session, test_user):
    """测试余额不足创建任务"""
    test_user.balance = 0
    await test_session.commit()
    
    service = TaskService(test_session)
    
    with pytest.raises(ZeroBalanceError):
        await service.create_task(
            user=test_user,
            task_data={
                "type": "RecaptchaV2Task",
                "websiteURL": "https://example.com",
                "websiteKey": "test-key",
            },
        )


# ===== Read 测试 =====

@pytest.mark.asyncio
async def test_get_task_success(test_session, test_user, test_task):
    """测试获取任务成功"""
    service = TaskService(test_session)
    
    task = await service.get_task(test_task.id, test_user)
    
    assert task.id == test_task.id
    assert task.user_id == test_user.id


@pytest.mark.asyncio
async def test_get_task_not_found(test_session, test_user):
    """测试获取不存在的任务"""
    service = TaskService(test_session)
    
    with pytest.raises(TaskNotFoundError):
        await service.get_task("non-existent-id", test_user)


@pytest.mark.asyncio
async def test_get_task_wrong_user(test_session, test_user, test_task):
    """测试获取其他用户的任务"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    
    # 创建另一个用户
    other_user = User(
        email="other@example.com",
        hashed_password="$2b$12$test_hash",
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(other_user)
    await test_session.commit()
    
    service = TaskService(test_session)
    
    # 尝试用另一个用户获取任务
    with pytest.raises(TaskNotFoundError):
        await service.get_task(test_task.id, other_user)


# ===== Update 测试 =====

@pytest.mark.asyncio
async def test_complete_task_success(test_session, test_user, test_task):
    """测试完成任务"""
    initial_balance = test_user.balance
    service = TaskService(test_session)
    
    await service.complete_task(test_task, "mock-recaptcha-token-12345")
    
    # 刷新数据
    await test_session.refresh(test_task)
    await test_session.refresh(test_user)
    
    assert test_task.status == TaskStatus.READY
    assert test_task.token == "mock-recaptcha-token-12345"
    assert test_task.cost > 0
    assert test_task.completed_at is not None
    
    # 检查余额扣除
    assert test_user.balance < initial_balance


@pytest.mark.asyncio
async def test_complete_task_creates_transaction(test_session, test_user, test_task):
    """测试完成任务创建交易记录"""
    service = TaskService(test_session)
    
    await service.complete_task(test_task, "mock-token")
    
    # 查询交易记录
    from sqlalchemy import select
    result = await test_session.execute(
        select(Transaction).where(
            Transaction.user_id == test_user.id,
            Transaction.task_id == test_task.id,
        )
    )
    transaction = result.scalar_one_or_none()
    
    assert transaction is not None
    assert transaction.type == TransactionType.DEDUCT
    assert transaction.amount < 0  # 扣款为负数


@pytest.mark.asyncio
async def test_fail_task(test_session, test_user, test_task):
    """测试标记任务失败"""
    service = TaskService(test_session)
    
    await service.fail_task(test_task, "CAPTCHA_UNSOLVABLE", "Failed to solve")
    
    await test_session.refresh(test_task)
    
    assert test_task.status == TaskStatus.FAILED
    assert test_task.error_code == "CAPTCHA_UNSOLVABLE"
    assert test_task.error_desc == "Failed to solve"
    assert test_task.completed_at is not None


# ===== Delete/Refund 测试 =====

@pytest.mark.asyncio
async def test_refund_task_success(test_session, test_user, completed_task):
    """测试退款成功"""
    initial_balance = test_user.balance
    service = TaskService(test_session)
    
    success = await service.refund_task(completed_task)
    
    assert success is True
    
    await test_session.refresh(test_user)
    assert test_user.balance > initial_balance


@pytest.mark.asyncio
async def test_refund_task_creates_transaction(test_session, test_user, completed_task):
    """测试退款创建交易记录"""
    service = TaskService(test_session)
    
    await service.refund_task(completed_task)
    
    # 查询退款交易
    from sqlalchemy import select
    result = await test_session.execute(
        select(Transaction).where(
            Transaction.user_id == test_user.id,
            Transaction.type == TransactionType.REFUND,
        )
    )
    transaction = result.scalar_one_or_none()
    
    assert transaction is not None
    assert transaction.amount > 0  # 退款为正数
    assert completed_task.id in transaction.task_id


@pytest.mark.asyncio
async def test_refund_pending_task(test_session, test_user, test_task):
    """测试退款未完成的任务（应该失败）"""
    service = TaskService(test_session)
    
    success = await service.refund_task(test_task)
    
    assert success is False  # 未完成的任务不能退款


@pytest.mark.asyncio
async def test_refund_task_no_cost(test_session, test_user, completed_task):
    """测试退款零费用任务"""
    completed_task.cost = 0
    await test_session.commit()
    
    service = TaskService(test_session)
    
    success = await service.refund_task(completed_task)
    
    assert success is False  # 零费用不能退款
