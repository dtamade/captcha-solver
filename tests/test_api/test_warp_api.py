# -*- coding: utf-8 -*-
"""
Warp.dev reCAPTCHA Enterprise API 测试

通过 HTTP API 测试 Warp.dev 的 reCAPTCHA Enterprise 验证码。

运行:
    pytest tests/test_api/test_warp_api.py -v -s

需要:
- Redis 服务运行中
- API Server 和 ARQ Worker 运行中
- 设置环境变量 RUN_WARP_TEST=1
"""

import asyncio
import os
import secrets

import pytest
import httpx
from loguru import logger

# 跳过条件
pytestmark = [
    pytest.mark.warp,
    pytest.mark.skipif(
        os.getenv("RUN_WARP_TEST") != "1",
        reason="Warp tests disabled. Set RUN_WARP_TEST=1 to enable."
    ),
]

# API 基础 URL
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Warp.dev URL
WARP_URL = "https://app.warp.dev/"

# HTTP 客户端超时
DEFAULT_TIMEOUT = httpx.Timeout(30.0, connect=10.0)
LONG_TIMEOUT = httpx.Timeout(180.0, connect=30.0)  # 任务可能需要较长时间


class TestWarpAPI:
    """Warp.dev API 测试"""
    
    access_token: str = None
    api_key: str = None
    
    @pytest.mark.asyncio
    async def test_01_setup_user(self):
        """创建测试用户并充值"""
        email = f"warp_test_{secrets.token_hex(4)}@example.com"
        password = "TestPassword123!"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            # 注册
            await client.post("/auth/register", json={"email": email, "password": password})
            
            # 登录
            login_resp = await client.post(
                "/auth/jwt/login",
                data={"username": email, "password": password},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            assert login_resp.status_code == 200
            TestWarpAPI.access_token = login_resp.json()["access_token"]
            
            # 获取 API Key
            key_resp = await client.get(
                "/user/api-key",
                headers={"Authorization": f"Bearer {TestWarpAPI.access_token}"}
            )
            TestWarpAPI.api_key = key_resp.json()["api_key"]
            
            # 充值
            deposit_resp = await client.post(
                "/payment/test-deposit",
                params={"amount": 10.0},
                headers={"Authorization": f"Bearer {TestWarpAPI.access_token}"}
            )
            if deposit_resp.status_code == 200:
                logger.info(f"User setup complete, balance: ${deposit_resp.json()['new_balance']}")
            else:
                pytest.skip("Test deposit not available")
    
    @pytest.mark.asyncio
    async def test_02_create_warp_task(self):
        """创建 Warp.dev reCAPTCHA 任务"""
        assert TestWarpAPI.api_key, "No API key"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=LONG_TIMEOUT) as client:
            response = await client.post(
                "/api/createTask",
                json={
                    "clientKey": TestWarpAPI.api_key,
                    "task": {
                        "type": "RecaptchaV2TaskProxyless",
                        "websiteURL": WARP_URL,
                        "websiteKey": "",  # Enterprise 模式
                    }
                }
            )
            assert response.status_code == 200
            
            data = response.json()
            if data["errorId"] == 0:
                TestWarpAPI.task_id = data["taskId"]
                logger.info(f"Warp task created: {TestWarpAPI.task_id}")
            else:
                pytest.fail(f"Failed to create task: {data}")
    
    @pytest.mark.asyncio
    async def test_03_poll_warp_result(self):
        """轮询 Warp.dev 任务结果"""
        if not hasattr(TestWarpAPI, 'task_id') or not TestWarpAPI.task_id:
            pytest.skip("No task created")
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            max_wait = 180  # 3 分钟
            poll_interval = 5
            elapsed = 0
            
            while elapsed < max_wait:
                response = await client.post(
                    "/api/getTaskResult",
                    json={
                        "clientKey": TestWarpAPI.api_key,
                        "taskId": TestWarpAPI.task_id,
                    }
                )
                assert response.status_code == 200
                
                data = response.json()
                
                if data.get("status") == "ready":
                    logger.info(f"✅ Warp reCAPTCHA solved!")
                    logger.info(f"Token: {data['solution']['gRecaptchaResponse'][:50]}...")
                    logger.info(f"Cost: ${data['cost']:.4f}")
                    return
                elif data.get("errorId") != 0 and data.get("status") is None:
                    # 任务失败
                    pytest.fail(f"❌ Task failed: {data.get('errorCode')} - {data.get('errorDescription')}")
                
                logger.info(f"Task status: {data.get('status', 'unknown')}, waiting... ({elapsed}s)")
                await asyncio.sleep(poll_interval)
                elapsed += poll_interval
            
            pytest.fail(f"Task not completed within {max_wait} seconds")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
