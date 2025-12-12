"""任务 API 测试"""

import pytest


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
