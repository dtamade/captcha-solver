"""Pytest 配置与 Fixtures"""

import asyncio
import uuid
from datetime import datetime, UTC
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from captcha_solver.main import app
from captcha_solver.database import Base, get_async_session
from captcha_solver.config import settings
from captcha_solver.auth import current_active_user


# 测试数据库 URL - 使用内存数据库确保每次测试隔离
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_engine():
    """创建测试数据库引擎 - 每个测试函数重新创建"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    await engine.dispose()


@pytest_asyncio.fixture
async def test_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """创建测试会话"""
    async_session_maker = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session_maker() as session:
        yield session


@pytest_asyncio.fixture
async def client(test_session) -> AsyncGenerator[AsyncClient, None]:
    """创建测试 HTTP 客户端"""
    
    async def override_get_session():
        yield test_session
    
    app.dependency_overrides[get_async_session] = override_get_session
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(test_session):
    """创建测试用户"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    
    user = User(
        email="test@example.com",
        hashed_password="$2b$12$test_hash",  # 不是真正的哈希，仅用于测试
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    
    test_session.add(user)
    await test_session.commit()
    await test_session.refresh(user)
    
    return user


@pytest_asyncio.fixture
async def authenticated_client(test_session, test_user) -> AsyncGenerator[AsyncClient, None]:
    """创建带认证的测试客户端 - 绕过JWT直接注入用户"""
    
    async def override_get_session():
        yield test_session
    
    async def override_current_user():
        return test_user
    
    app.dependency_overrides[get_async_session] = override_get_session
    app.dependency_overrides[current_active_user] = override_current_user
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_task(test_session, test_user):
    """创建测试任务"""
    from captcha_solver.domain.models import Task, TaskType, TaskStatus
    
    task = Task(
        id=str(uuid.uuid4()),
        user_id=test_user.id,
        type=TaskType.RECAPTCHA_V2,
        website_url="https://example.com",
        website_key="6Le-test-key",
        status=TaskStatus.PENDING,
    )
    
    test_session.add(task)
    await test_session.commit()
    await test_session.refresh(task)
    
    return task


@pytest_asyncio.fixture
async def completed_task(test_session, test_user):
    """创建已完成的测试任务"""
    from captcha_solver.domain.models import Task, TaskType, TaskStatus
    
    task = Task(
        id=str(uuid.uuid4()),
        user_id=test_user.id,
        type=TaskType.RECAPTCHA_V2,
        website_url="https://example.com",
        website_key="6Le-test-key",
        status=TaskStatus.READY,
        token="mock-recaptcha-token-12345",
        cost=0.00299,
        completed_at=datetime.now(UTC),
    )
    
    test_session.add(task)
    await test_session.commit()
    await test_session.refresh(task)
    
    return task


@pytest_asyncio.fixture
async def failed_task(test_session, test_user):
    """创建失败的测试任务"""
    from captcha_solver.domain.models import Task, TaskType, TaskStatus
    
    task = Task(
        id=str(uuid.uuid4()),
        user_id=test_user.id,
        type=TaskType.RECAPTCHA_V2,
        website_url="https://example.com",
        website_key="6Le-test-key",
        status=TaskStatus.FAILED,
        error_code="CAPTCHA_UNSOLVABLE",
        error_desc="Failed to solve captcha",
        completed_at=datetime.now(UTC),
    )
    
    test_session.add(task)
    await test_session.commit()
    await test_session.refresh(task)
    
    return task


@pytest_asyncio.fixture
async def test_transaction(test_session, test_user):
    """创建测试交易记录"""
    from captcha_solver.domain.models import Transaction, TransactionType
    
    transaction = Transaction(
        user_id=test_user.id,
        type=TransactionType.DEPOSIT,
        amount=50.0,
        balance_after=150.0,
        description="Test deposit",
    )
    
    test_session.add(transaction)
    await test_session.commit()
    await test_session.refresh(transaction)
    
    return transaction


@pytest_asyncio.fixture
async def test_payment(test_session, test_user):
    """创建测试支付记录"""
    from captcha_solver.domain.models import Payment, PaymentStatus
    
    payment = Payment(
        id=str(uuid.uuid4()),
        user_id=test_user.id,
        amount=50.0,
        bonus_amount=2.5,
        payment_method="stripe",
        status=PaymentStatus.PENDING,
    )
    
    test_session.add(payment)
    await test_session.commit()
    await test_session.refresh(payment)
    
    return payment
