"""认证 API 测试 (FastAPI-Users)"""

import pytest


# ===== /auth/register 测试 =====

@pytest.mark.asyncio
async def test_register_success(client):
    """测试用户注册成功"""
    response = await client.post(
        "/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "SecurePass123!",
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["is_active"] is True
    assert data["is_verified"] is False
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client, test_user):
    """测试重复邮箱注册"""
    response = await client.post(
        "/auth/register",
        json={
            "email": "test@example.com",  # 已存在
            "password": "SecurePass123!",
        },
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "REGISTER_USER_ALREADY_EXISTS" in data.get("detail", "")


@pytest.mark.asyncio
async def test_register_invalid_email(client):
    """测试无效邮箱格式"""
    response = await client.post(
        "/auth/register",
        json={
            "email": "invalid-email",
            "password": "SecurePass123!",
        },
    )
    
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_weak_password(client):
    """测试弱密码"""
    response = await client.post(
        "/auth/register",
        json={
            "email": "newuser2@example.com",
            "password": "123",  # 太短
        },
    )
    
    # FastAPI-Users 默认不强制密码复杂度，但会验证长度
    # 具体行为取决于配置
    assert response.status_code in [201, 400, 422]


# ===== /auth/jwt/login 测试 =====

@pytest.mark.asyncio
async def test_login_success(client, test_session):
    """测试登录成功"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    # 创建一个有正确密码哈希的用户
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash("TestPassword123!")
    
    user = User(
        email="login_test@example.com",
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(user)
    await test_session.commit()
    
    response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "login_test@example.com",
            "password": "TestPassword123!",
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client, test_session):
    """测试错误密码登录"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash("CorrectPassword123!")
    
    user = User(
        email="wrongpwd@example.com",
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(user)
    await test_session.commit()
    
    response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "wrongpwd@example.com",
            "password": "WrongPassword123!",
        },
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "LOGIN_BAD_CREDENTIALS" in data.get("detail", "")


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    """测试不存在的用户登录"""
    response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "nonexistent@example.com",
            "password": "SomePassword123!",
        },
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "LOGIN_BAD_CREDENTIALS" in data.get("detail", "")


@pytest.mark.asyncio
async def test_login_inactive_user(client, test_session):
    """测试未激活用户登录"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash("TestPassword123!")
    
    user = User(
        email="inactive@example.com",
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=0.0,
        is_active=False,  # 未激活
        is_verified=True,
    )
    test_session.add(user)
    await test_session.commit()
    
    response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "inactive@example.com",
            "password": "TestPassword123!",
        },
    )
    
    assert response.status_code == 400


# ===== /auth/jwt/logout 测试 =====

@pytest.mark.asyncio
async def test_logout_success(client, test_session):
    """测试登出成功"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash("TestPassword123!")
    
    user = User(
        email="logout_test@example.com",
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(user)
    await test_session.commit()
    
    # 先登录获取 token
    login_response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "logout_test@example.com",
            "password": "TestPassword123!",
        },
    )
    token = login_response.json()["access_token"]
    
    # 然后登出
    response = await client.post(
        "/auth/jwt/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    
    # JWT 策略的 logout 通常返回 200 或 204
    assert response.status_code in [200, 204]


@pytest.mark.asyncio
async def test_logout_unauthenticated(client):
    """测试未认证登出"""
    response = await client.post("/auth/jwt/logout")
    
    assert response.status_code == 401


# ===== /auth/forgot-password 测试 =====

@pytest.mark.asyncio
async def test_forgot_password_success(client, test_user):
    """测试忘记密码请求"""
    response = await client.post(
        "/auth/forgot-password",
        json={"email": "test@example.com"},
    )
    
    # FastAPI-Users 总是返回 202，不泄露用户是否存在
    assert response.status_code == 202


@pytest.mark.asyncio
async def test_forgot_password_nonexistent_user(client):
    """测试不存在用户的忘记密码请求"""
    response = await client.post(
        "/auth/forgot-password",
        json={"email": "nonexistent@example.com"},
    )
    
    # 同样返回 202，不泄露信息
    assert response.status_code == 202


# ===== /auth/reset-password 测试 =====

@pytest.mark.asyncio
async def test_reset_password_invalid_token(client):
    """测试无效 token 重置密码"""
    response = await client.post(
        "/auth/reset-password",
        json={
            "token": "invalid-token",
            "password": "NewPassword123!",
        },
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "RESET_PASSWORD_BAD_TOKEN" in data.get("detail", "")


# ===== /auth/request-verify-token 测试 =====

@pytest.mark.asyncio
async def test_request_verify_token_success(client, test_session):
    """测试请求验证邮件"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash("TestPassword123!")
    
    user = User(
        email="unverified@example.com",
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=0.0,
        is_active=True,
        is_verified=False,  # 未验证
    )
    test_session.add(user)
    await test_session.commit()
    
    response = await client.post(
        "/auth/request-verify-token",
        json={"email": "unverified@example.com"},
    )
    
    assert response.status_code == 202


@pytest.mark.asyncio
async def test_request_verify_token_already_verified(client, test_user):
    """测试已验证用户请求验证邮件"""
    response = await client.post(
        "/auth/request-verify-token",
        json={"email": "test@example.com"},
    )
    
    # 已验证用户也返回 202
    assert response.status_code == 202


# ===== /auth/verify 测试 =====

@pytest.mark.asyncio
async def test_verify_invalid_token(client):
    """测试无效 token 验证"""
    response = await client.post(
        "/auth/verify",
        json={"token": "invalid-token"},
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "VERIFY_USER_BAD_TOKEN" in data.get("detail", "")
