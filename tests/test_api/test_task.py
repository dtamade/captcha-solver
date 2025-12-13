"""任务 API 测试"""

import pytest


# ===== createTask 测试 =====

@pytest.mark.asyncio
async def test_create_task(client, test_user):
    """测试创建任务"""
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": test_user.api_key,
            "task": {
                "type": "RecaptchaV2Task",
                "websiteURL": "https://example.com",
                "websiteKey": "6Le-test-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    assert data["taskId"] is not None


@pytest.mark.asyncio
async def test_create_task_recaptcha_v2_proxyless(client, test_user):
    """测试创建 RecaptchaV2TaskProxyless 任务"""
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": test_user.api_key,
            "task": {
                "type": "RecaptchaV2TaskProxyless",
                "websiteURL": "https://example.com",
                "websiteKey": "6Le-test-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    assert data["taskId"] is not None


@pytest.mark.asyncio
async def test_create_task_recaptcha_v2_invisible(client, test_user):
    """测试创建 RecaptchaV2TaskInvisible 任务"""
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": test_user.api_key,
            "task": {
                "type": "RecaptchaV2TaskInvisible",
                "websiteURL": "https://example.com",
                "websiteKey": "6Le-test-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0


@pytest.mark.asyncio
async def test_create_task_hcaptcha(client, test_user):
    """测试创建 HCaptchaTask 任务"""
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": test_user.api_key,
            "task": {
                "type": "HCaptchaTask",
                "websiteURL": "https://example.com",
                "websiteKey": "test-hcaptcha-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0


@pytest.mark.asyncio
async def test_create_task_invalid_type(client, test_user):
    """测试创建无效类型任务"""
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": test_user.api_key,
            "task": {
                "type": "InvalidTask",
                "websiteURL": "https://example.com",
                "websiteKey": "test-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 3  # INVALID_TASK_TYPE


@pytest.mark.asyncio
async def test_create_task_invalid_api_key(client):
    """测试使用无效 API Key 创建任务"""
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": "invalid-api-key",
            "task": {
                "type": "RecaptchaV2Task",
                "websiteURL": "https://example.com",
                "websiteKey": "test-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 2  # KEY_NOT_EXIST


@pytest.mark.asyncio
async def test_create_task_zero_balance(client, test_session, test_user):
    """测试余额不足时创建任务"""
    # 将用户余额设为 0
    test_user.balance = 0
    await test_session.commit()
    
    response = await client.post(
        "/api/createTask",
        json={
            "clientKey": test_user.api_key,
            "task": {
                "type": "RecaptchaV2Task",
                "websiteURL": "https://example.com",
                "websiteKey": "test-key",
            },
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 10  # ZERO_BALANCE


# ===== getTaskResult 测试 =====

@pytest.mark.asyncio
async def test_get_task_result_not_found(client, test_user):
    """测试获取不存在的任务"""
    response = await client.post(
        "/api/getTaskResult",
        json={
            "clientKey": test_user.api_key,
            "taskId": "non-existent-id",
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 12  # NO_SUCH_TASK


@pytest.mark.asyncio
async def test_get_task_result_processing(client, test_user, test_task):
    """测试获取处理中的任务结果"""
    response = await client.post(
        "/api/getTaskResult",
        json={
            "clientKey": test_user.api_key,
            "taskId": test_task.id,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    assert data["status"] == "processing"


@pytest.mark.asyncio
async def test_get_task_result_ready(client, test_user, completed_task):
    """测试获取已完成的任务结果"""
    response = await client.post(
        "/api/getTaskResult",
        json={
            "clientKey": test_user.api_key,
            "taskId": completed_task.id,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    assert data["status"] == "ready"
    assert "solution" in data
    assert data["solution"]["gRecaptchaResponse"] == "mock-recaptcha-token-12345"
    assert data["cost"] == 0.00299


@pytest.mark.asyncio
async def test_get_task_result_failed(client, test_user, failed_task):
    """测试获取失败的任务结果"""
    response = await client.post(
        "/api/getTaskResult",
        json={
            "clientKey": test_user.api_key,
            "taskId": failed_task.id,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 21  # TASK_UNSOLVABLE
    assert data["errorCode"] == "CAPTCHA_UNSOLVABLE"


@pytest.mark.asyncio
async def test_get_task_result_invalid_api_key(client, test_task):
    """测试使用无效 API Key 获取任务结果"""
    response = await client.post(
        "/api/getTaskResult",
        json={
            "clientKey": "invalid-api-key",
            "taskId": test_task.id,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 2  # KEY_NOT_EXIST


# ===== reportIncorrect 测试 =====

@pytest.mark.asyncio
async def test_report_incorrect_success(client, test_user, completed_task):
    """测试报告错误结果成功"""
    response = await client.post(
        "/api/reportIncorrect",
        json={
            "clientKey": test_user.api_key,
            "taskId": completed_task.id,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    assert data["status"] == "success"


@pytest.mark.asyncio
async def test_report_incorrect_task_not_found(client, test_user):
    """测试报告不存在的任务"""
    response = await client.post(
        "/api/reportIncorrect",
        json={
            "clientKey": test_user.api_key,
            "taskId": "non-existent-id",
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 12  # NO_SUCH_TASK


@pytest.mark.asyncio
async def test_report_incorrect_pending_task(client, test_user, test_task):
    """测试报告未完成的任务"""
    response = await client.post(
        "/api/reportIncorrect",
        json={
            "clientKey": test_user.api_key,
            "taskId": test_task.id,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["errorId"] == 0
    # 未完成的任务不能退款
    assert data["status"] == "already_refunded"
