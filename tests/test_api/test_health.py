"""健康检查 API 测试"""

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """测试健康检查端点"""
    response = await client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "2.0.0"


@pytest.mark.asyncio
async def test_get_balance(client, test_user):
    """测试获取余额"""
    response = await client.post(
        "/api/getBalance",
        json={"clientKey": test_user.api_key},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    assert data["balance"] == 100.0


@pytest.mark.asyncio
async def test_get_balance_invalid_key(client):
    """测试无效 API Key"""
    response = await client.post(
        "/api/getBalance",
        json={"clientKey": "invalid-key"},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 2  # KEY_NOT_EXIST
