"""用户业务 API 测试"""

import pytest


# ===== /user/api-key 测试 =====

@pytest.mark.asyncio
async def test_get_api_key(authenticated_client, test_user):
    """测试获取 API Key"""
    response = await authenticated_client.get("/user/api-key")
    
    assert response.status_code == 200
    data = response.json()
    assert data["api_key"] == test_user.api_key


@pytest.mark.asyncio
async def test_get_api_key_unauthenticated(client):
    """测试未认证获取 API Key"""
    response = await client.get("/user/api-key")
    
    assert response.status_code == 401


# ===== /user/api-key/regenerate 测试 =====

@pytest.mark.asyncio
async def test_regenerate_api_key(authenticated_client, test_user):
    """测试重新生成 API Key"""
    old_key = test_user.api_key
    
    response = await authenticated_client.post("/user/api-key/regenerate")
    
    assert response.status_code == 200
    data = response.json()
    assert data["api_key"] is not None
    assert data["api_key"] != old_key
    assert len(data["api_key"]) == 64  # 32 bytes hex = 64 chars


@pytest.mark.asyncio
async def test_regenerate_api_key_unauthenticated(client):
    """测试未认证重新生成 API Key"""
    response = await client.post("/user/api-key/regenerate")
    
    assert response.status_code == 401


# ===== /user/stats 测试 =====

@pytest.mark.asyncio
async def test_get_user_stats(authenticated_client, test_user):
    """测试获取用户统计信息"""
    response = await authenticated_client.get("/user/stats")
    
    assert response.status_code == 200
    data = response.json()
    assert "total_tasks" in data
    assert "successful_tasks" in data
    assert "failed_tasks" in data
    assert "total_spent" in data
    assert "total_deposited" in data
    # 初始状态都是 0
    assert data["total_tasks"] == 0
    assert data["successful_tasks"] == 0
    assert data["failed_tasks"] == 0


@pytest.mark.asyncio
async def test_get_user_stats_with_tasks(authenticated_client, test_user, completed_task, failed_task):
    """测试有任务时获取用户统计信息"""
    response = await authenticated_client.get("/user/stats")
    
    assert response.status_code == 200
    data = response.json()
    assert data["total_tasks"] == 2
    assert data["successful_tasks"] == 1
    assert data["failed_tasks"] == 1
    assert data["total_spent"] == completed_task.cost


@pytest.mark.asyncio
async def test_get_user_stats_unauthenticated(client):
    """测试未认证获取用户统计"""
    response = await client.get("/user/stats")
    
    assert response.status_code == 401


# ===== /user/transactions 测试 =====

@pytest.mark.asyncio
async def test_get_transactions_empty(authenticated_client, test_user):
    """测试获取空交易记录"""
    response = await authenticated_client.get("/user/transactions")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0


@pytest.mark.asyncio
async def test_get_transactions(authenticated_client, test_user, test_transaction):
    """测试获取交易记录"""
    response = await authenticated_client.get("/user/transactions")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    
    tx = data[0]
    assert tx["id"] == test_transaction.id
    assert tx["type"] == "deposit"
    assert tx["amount"] == 50.0
    assert tx["balance_after"] == 150.0
    assert tx["description"] == "Test deposit"


@pytest.mark.asyncio
async def test_get_transactions_pagination(authenticated_client, test_user, test_session):
    """测试交易记录分页"""
    from captcha_solver.domain.models import Transaction, TransactionType
    
    # 创建多条交易记录
    for i in range(10):
        transaction = Transaction(
            user_id=test_user.id,
            type=TransactionType.DEDUCT,
            amount=-0.01,
            balance_after=100.0 - (i + 1) * 0.01,
            description=f"Test transaction {i}",
        )
        test_session.add(transaction)
    await test_session.commit()
    
    # 测试分页 - 获取前5条
    response = await authenticated_client.get("/user/transactions?limit=5&offset=0")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5
    
    # 测试分页 - 获取后5条
    response = await authenticated_client.get("/user/transactions?limit=5&offset=5")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5


@pytest.mark.asyncio
async def test_get_transactions_unauthenticated(client):
    """测试未认证获取交易记录"""
    response = await client.get("/user/transactions")
    
    assert response.status_code == 401
