"""2captcha 兼容 API 测试"""

import pytest


# ===== /in.php 测试 =====

@pytest.mark.asyncio
async def test_in_php_create_task(client, test_user):
    """测试通过 in.php 创建任务"""
    response = await client.get(
        "/in.php",
        params={
            "key": test_user.api_key,
            "method": "userrecaptcha",
            "googlekey": "6Le-test-key",
            "pageurl": "https://example.com",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("OK|")
    task_id = text.split("|")[1]
    assert len(task_id) > 0


@pytest.mark.asyncio
async def test_in_php_create_invisible_task(client, test_user):
    """测试通过 in.php 创建隐形验证码任务"""
    response = await client.get(
        "/in.php",
        params={
            "key": test_user.api_key,
            "method": "userrecaptcha",
            "googlekey": "6Le-test-key",
            "pageurl": "https://example.com",
            "invisible": 1,
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("OK|")


@pytest.mark.asyncio
async def test_in_php_post_method(client, test_user):
    """测试通过 POST 方法使用 in.php"""
    response = await client.post(
        "/in.php",
        params={
            "key": test_user.api_key,
            "method": "userrecaptcha",
            "googlekey": "6Le-test-key",
            "pageurl": "https://example.com",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("OK|")


@pytest.mark.asyncio
async def test_in_php_invalid_key(client):
    """测试使用无效 API Key"""
    response = await client.get(
        "/in.php",
        params={
            "key": "invalid-key",
            "method": "userrecaptcha",
            "googlekey": "6Le-test-key",
            "pageurl": "https://example.com",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("ERROR_")


@pytest.mark.asyncio
async def test_in_php_zero_balance(client, test_session, test_user):
    """测试余额不足"""
    test_user.balance = 0
    await test_session.commit()
    
    response = await client.get(
        "/in.php",
        params={
            "key": test_user.api_key,
            "method": "userrecaptcha",
            "googlekey": "6Le-test-key",
            "pageurl": "https://example.com",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("ERROR_")


# ===== /res.php 测试 =====

@pytest.mark.asyncio
async def test_res_php_get_balance(client, test_user):
    """测试通过 res.php 获取余额"""
    response = await client.get(
        "/res.php",
        params={
            "key": test_user.api_key,
            "action": "getbalance",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert float(text) == 100.0


@pytest.mark.asyncio
async def test_res_php_get_result_not_ready(client, test_user, test_task):
    """测试获取处理中的任务结果"""
    response = await client.get(
        "/res.php",
        params={
            "key": test_user.api_key,
            "action": "get",
            "id": test_task.id,
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text == "CAPCHA_NOT_READY"


@pytest.mark.asyncio
async def test_res_php_get_result_ready(client, test_user, completed_task):
    """测试获取已完成的任务结果"""
    response = await client.get(
        "/res.php",
        params={
            "key": test_user.api_key,
            "action": "get",
            "id": completed_task.id,
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("OK|")
    token = text.split("|")[1]
    assert token == "mock-recaptcha-token-12345"


@pytest.mark.asyncio
async def test_res_php_get_result_failed(client, test_user, failed_task):
    """测试获取失败的任务结果"""
    response = await client.get(
        "/res.php",
        params={
            "key": test_user.api_key,
            "action": "get",
            "id": failed_task.id,
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("ERROR_")


@pytest.mark.asyncio
async def test_res_php_invalid_key(client, test_task):
    """测试使用无效 API Key"""
    response = await client.get(
        "/res.php",
        params={
            "key": "invalid-key",
            "action": "get",
            "id": test_task.id,
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("ERROR_")


@pytest.mark.asyncio
async def test_res_php_wrong_action(client, test_user):
    """测试无效的 action"""
    response = await client.get(
        "/res.php",
        params={
            "key": test_user.api_key,
            "action": "invalid_action",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text == "ERROR_WRONG_ACTION"


@pytest.mark.asyncio
async def test_res_php_task_not_found(client, test_user):
    """测试获取不存在的任务"""
    response = await client.get(
        "/res.php",
        params={
            "key": test_user.api_key,
            "action": "get",
            "id": "non-existent-task-id",
        },
    )
    
    assert response.status_code == 200
    text = response.text
    assert text.startswith("ERROR_")
