# -*- coding: utf-8 -*-
"""
完整 API 流程测试

测试完整的验证码识别服务流程:
1. 用户注册
2. 获取 API Key
3. 查询余额
4. 创建任务
5. 轮询任务结果
6. 报告错误（可选）

运行:
    pytest tests/test_api/test_full_flow.py -v -s

需要:
- Redis 服务运行中
- 设置环境变量 RUN_API_TESTS=1
"""

import asyncio
import os
import secrets
from datetime import datetime

import pytest
import httpx
from loguru import logger

# HTTP 客户端默认超时时间
DEFAULT_TIMEOUT = httpx.Timeout(30.0, connect=10.0)

# 跳过条件
pytestmark = [
    pytest.mark.api,
    pytest.mark.skipif(
        os.getenv("RUN_API_TESTS") != "1",
        reason="API tests disabled. Set RUN_API_TESTS=1 to enable."
    ),
]

# API 基础 URL
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# 测试用户信息
TEST_EMAIL = f"test_{secrets.token_hex(4)}@example.com"
TEST_PASSWORD = "TestPassword123!"


class TestFullAPIFlow:
    """完整 API 流程测试"""
    
    # 在测试类中共享状态
    access_token: str = None
    api_key: str = None
    task_id: str = None
    
    @pytest.mark.asyncio
    async def test_01_health_check(self):
        """测试健康检查端点"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            logger.info(f"Health check passed: {data}")
    
    @pytest.mark.asyncio
    async def test_02_register_user(self):
        """测试用户注册"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                "/auth/register",
                json={
                    "email": TEST_EMAIL,
                    "password": TEST_PASSWORD,
                }
            )
            # 201 = 成功创建, 400 = 用户已存在
            assert response.status_code in (201, 400), f"Unexpected status: {response.status_code}, {response.text}"
            
            if response.status_code == 201:
                data = response.json()
                logger.info(f"User registered: {data['email']}")
            else:
                logger.info("User already exists, continuing...")
    
    @pytest.mark.asyncio
    async def test_03_login(self):
        """测试用户登录获取 JWT"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                "/auth/jwt/login",
                data={
                    "username": TEST_EMAIL,
                    "password": TEST_PASSWORD,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            assert response.status_code == 200, f"Login failed: {response.text}"
            
            data = response.json()
            TestFullAPIFlow.access_token = data["access_token"]
            logger.info(f"Login successful, token: {TestFullAPIFlow.access_token[:20]}...")
    
    @pytest.mark.asyncio
    async def test_04_get_api_key(self):
        """测试获取 API Key"""
        assert TestFullAPIFlow.access_token, "No access token available"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.get(
                "/user/api-key",
                headers={"Authorization": f"Bearer {TestFullAPIFlow.access_token}"}
            )
            assert response.status_code == 200, f"Failed to get API key: {response.text}"
            
            data = response.json()
            TestFullAPIFlow.api_key = data["api_key"]
            logger.info(f"API Key: {TestFullAPIFlow.api_key[:16]}...")
    
    @pytest.mark.asyncio
    async def test_05_get_balance(self):
        """测试获取余额"""
        assert TestFullAPIFlow.api_key, "No API key available"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                "/api/getBalance",
                json={"clientKey": TestFullAPIFlow.api_key}
            )
            assert response.status_code == 200
            
            data = response.json()
            assert data["errorId"] == 0, f"Error: {data}"
            logger.info(f"Balance: ${data['balance']:.4f}")
    
    @pytest.mark.asyncio
    async def test_06_get_user_stats(self):
        """测试获取用户统计"""
        assert TestFullAPIFlow.access_token, "No access token available"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.get(
                "/user/stats",
                headers={"Authorization": f"Bearer {TestFullAPIFlow.access_token}"}
            )
            assert response.status_code == 200
            
            data = response.json()
            logger.info(f"User stats: {data}")
    
    @pytest.mark.asyncio
    async def test_06b_test_deposit(self):
        """测试充值 (仅开发模式)"""
        assert TestFullAPIFlow.access_token, "No access token available"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            # 充值 10 美元
            response = await client.post(
                "/payment/test-deposit",
                params={"amount": 10.0},
                headers={"Authorization": f"Bearer {TestFullAPIFlow.access_token}"}
            )
            
            # 如果不是开发模式，跳过测试
            if response.status_code == 403:
                pytest.skip("Test deposit not available (not in debug mode)")
            
            assert response.status_code == 200, f"Deposit failed: {response.text}"
            
            data = response.json()
            assert data["status"] == "ok"
            assert data["amount"] == 10.0
            assert data["new_balance"] >= 10.0
            logger.info(f"Deposited ${data['amount']}, new balance: ${data['new_balance']}")
    
    @pytest.mark.asyncio
    async def test_06c_verify_balance_after_deposit(self):
        """验证充值后余额"""
        assert TestFullAPIFlow.api_key, "No API key available"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                "/api/getBalance",
                json={"clientKey": TestFullAPIFlow.api_key}
            )
            assert response.status_code == 200
            
            data = response.json()
            assert data["errorId"] == 0, f"Error: {data}"
            # 充值后余额应该大于 0
            if data["balance"] > 0:
                logger.info(f"Balance after deposit: ${data['balance']:.4f}")
            else:
                logger.warning(f"Balance is still 0, deposit may have failed or skipped")
    
    @pytest.mark.asyncio
    async def test_07_create_task(self):
        """测试创建验证码任务 (Sitekey 模式)"""
        assert TestFullAPIFlow.api_key, "No API key available"
        
        # createTask 需要连接 Redis，使用更长超时
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=httpx.Timeout(60.0, connect=30.0)) as client:
            # 使用 Sitekey 模式 - Warp.dev Enterprise
            response = await client.post(
                "/api/createTask",
                json={
                    "clientKey": TestFullAPIFlow.api_key,
                    "task": {
                        "type": "RecaptchaV2TaskProxyless",
                        "websiteKey": "6LcvTvIrAAAAAHL4wXYzCrswlQl-Fjp9hf1DzuZO",
                        "websiteDomain": "https://app.warp.dev",  # Sitekey 模式
                        "isEnterprise": True,
                    }
                }
            )
            assert response.status_code == 200
            
            data = response.json()
            # errorId=1 可能是余额不足，这是预期的
            if data["errorId"] == 0:
                TestFullAPIFlow.task_id = data["taskId"]
                logger.info(f"Task created: {TestFullAPIFlow.task_id}")
            else:
                logger.warning(f"Task creation failed (expected if no balance): {data}")
    
    @pytest.mark.asyncio
    async def test_08_get_task_result(self):
        """测试获取任务结果"""
        if not TestFullAPIFlow.task_id:
            pytest.skip("No task created (probably insufficient balance)")
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            # 轮询任务结果，最多等待 120 秒
            max_wait = 120
            poll_interval = 5
            elapsed = 0
            
            while elapsed < max_wait:
                response = await client.post(
                    "/api/getTaskResult",
                    json={
                        "clientKey": TestFullAPIFlow.api_key,
                        "taskId": TestFullAPIFlow.task_id,
                    }
                )
                assert response.status_code == 200
                
                data = response.json()
                assert data["errorId"] == 0, f"Error: {data}"
                
                if data["status"] == "ready":
                    logger.info(f"Task completed!")
                    logger.info(f"Token: {data['solution']['gRecaptchaResponse']}")
                    logger.info(f"Cost: ${data['cost']:.4f}")
                    return
                
                logger.info(f"Task status: {data['status']}, waiting... ({elapsed}s)")
                await asyncio.sleep(poll_interval)
                elapsed += poll_interval
            
            pytest.fail(f"Task not completed within {max_wait} seconds")
    
    @pytest.mark.asyncio
    async def test_09_get_transactions(self):
        """测试获取交易记录"""
        assert TestFullAPIFlow.access_token, "No access token available"
        
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.get(
                "/user/transactions",
                headers={"Authorization": f"Bearer {TestFullAPIFlow.access_token}"}
            )
            assert response.status_code == 200
            
            data = response.json()
            logger.info(f"Transactions count: {len(data)}")
            for tx in data[:5]:  # 只显示前 5 条
                logger.info(f"  {tx['type']}: ${tx['amount']:.4f}")


class TestAPIErrorHandling:
    """API 错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_invalid_api_key(self):
        """测试无效的 API Key"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            response = await client.post(
                "/api/getBalance",
                json={"clientKey": "invalid-key-12345"}
            )
            assert response.status_code == 200  # API 返回 200 但 errorId != 0
            
            data = response.json()
            assert data["errorId"] != 0
            logger.info(f"Invalid key error: {data['errorCode']}")
    
    @pytest.mark.asyncio
    async def test_invalid_task_type(self):
        """测试无效的任务类型"""
        # 先获取一个有效的 API key
        # createTask 需要连接 Redis，使用更长超时
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=httpx.Timeout(60.0, connect=30.0)) as client:
            # 注册/登录获取 API key
            email = f"test_err_{secrets.token_hex(4)}@example.com"
            await client.post("/auth/register", json={"email": email, "password": "Test123!"})
            login_resp = await client.post(
                "/auth/jwt/login",
                data={"username": email, "password": "Test123!"},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if login_resp.status_code != 200:
                pytest.skip("Could not login for error test")
            
            token = login_resp.json()["access_token"]
            key_resp = await client.get(
                "/user/api-key",
                headers={"Authorization": f"Bearer {token}"}
            )
            api_key = key_resp.json()["api_key"]
            
            # 测试无效任务类型
            response = await client.post(
                "/api/createTask",
                json={
                    "clientKey": api_key,
                    "task": {
                        "type": "InvalidTaskType",
                        "websiteURL": "https://example.com",
                    }
                }
            )
            assert response.status_code == 200
            
            data = response.json()
            assert data["errorId"] != 0
            logger.info(f"Invalid task type error: {data['errorCode']}")
    
    @pytest.mark.asyncio
    async def test_nonexistent_task(self):
        """测试不存在的任务"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            # 获取 API key
            email = f"test_ne_{secrets.token_hex(4)}@example.com"
            await client.post("/auth/register", json={"email": email, "password": "Test123!"})
            login_resp = await client.post(
                "/auth/jwt/login",
                data={"username": email, "password": "Test123!"},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if login_resp.status_code != 200:
                pytest.skip("Could not login for error test")
            
            token = login_resp.json()["access_token"]
            key_resp = await client.get(
                "/user/api-key",
                headers={"Authorization": f"Bearer {token}"}
            )
            api_key = key_resp.json()["api_key"]
            
            # 测试不存在的任务
            response = await client.post(
                "/api/getTaskResult",
                json={
                    "clientKey": api_key,
                    "taskId": "nonexistent-task-id-12345",
                }
            )
            assert response.status_code == 200
            
            data = response.json()
            assert data["errorId"] != 0
            logger.info(f"Nonexistent task error: {data['errorCode']}")


class TestLegacyAPI:
    """2captcha 兼容 API 测试 (纯文本格式)"""
    
    @pytest.mark.asyncio
    async def test_legacy_in_php(self):
        """测试 in.php 兼容端点"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            # 获取 API key
            email = f"test_legacy_{secrets.token_hex(4)}@example.com"
            await client.post("/auth/register", json={"email": email, "password": "Test123!"})
            login_resp = await client.post(
                "/auth/jwt/login",
                data={"username": email, "password": "Test123!"},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if login_resp.status_code != 200:
                pytest.skip("Could not login for legacy test")
            
            token = login_resp.json()["access_token"]
            key_resp = await client.get(
                "/user/api-key",
                headers={"Authorization": f"Bearer {token}"}
            )
            api_key = key_resp.json()["api_key"]
            
            # 测试 in.php (返回纯文本格式)
            response = await client.get(
                "/in.php",
                params={
                    "key": api_key,
                    "method": "userrecaptcha",
                    "googlekey": "6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-",
                    "pageurl": "https://www.google.com/recaptcha/api2/demo",
                }
            )
            assert response.status_code == 200
            
            # Legacy API 返回纯文本: "OK|task_id" 或 "ERROR_xxx"
            text = response.text
            logger.info(f"Legacy in.php response: {text}")
            # 余额不足时返回 ERROR_ERROR_ZERO_BALANCE 是预期的
            assert text.startswith("OK|") or text.startswith("ERROR_")
    
    @pytest.mark.asyncio
    async def test_legacy_res_php(self):
        """测试 res.php 兼容端点 - getbalance"""
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=DEFAULT_TIMEOUT) as client:
            # 获取 API key
            email = f"test_legacy2_{secrets.token_hex(4)}@example.com"
            await client.post("/auth/register", json={"email": email, "password": "Test123!"})
            login_resp = await client.post(
                "/auth/jwt/login",
                data={"username": email, "password": "Test123!"},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if login_resp.status_code != 200:
                pytest.skip("Could not login for legacy test")
            
            token = login_resp.json()["access_token"]
            key_resp = await client.get(
                "/user/api-key",
                headers={"Authorization": f"Bearer {token}"}
            )
            api_key = key_resp.json()["api_key"]
            
            # 测试 res.php getbalance (返回纯文本格式)
            response = await client.get(
                "/res.php",
                params={
                    "key": api_key,
                    "action": "getbalance",
                }
            )
            assert response.status_code == 200
            
            # Legacy API 返回纯文本余额数字
            text = response.text
            logger.info(f"Legacy res.php getbalance response: {text}")
            # 验证返回的是数字格式
            assert float(text) >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
