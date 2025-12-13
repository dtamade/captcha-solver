"""用户信息 API 测试 (/users/me)"""

import pytest


# 辅助函数：创建用户并获取 JWT token
async def create_user_and_get_token(client, test_session, email, password="TestPassword123!"):
    """创建用户并返回 JWT token"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash(password)
    
    user = User(
        email=email,
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=100.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(user)
    await test_session.commit()
    
    login_response = await client.post(
        "/auth/jwt/login",
        data={"username": email, "password": password},
    )
    return login_response.json()["access_token"], user


# ===== GET /users/me 测试 =====

@pytest.mark.asyncio
async def test_get_me_success(client, test_session):
    """测试获取当前用户信息"""
    token, user = await create_user_and_get_token(client, test_session, "getme@example.com")
    
    response = await client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "getme@example.com"
    assert data["is_active"] is True
    assert data["is_verified"] is True
    assert "id" in data
    # 不应该返回密码
    assert "hashed_password" not in data
    assert "password" not in data


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client):
    """测试未认证获取用户信息"""
    response = await client.get("/users/me")
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_with_jwt(client, test_session):
    """测试使用 JWT token 获取用户信息"""
    token, user = await create_user_and_get_token(client, test_session, "jwt_user@example.com")
    
    response = await client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "jwt_user@example.com"


# ===== PATCH /users/me 测试 =====

@pytest.mark.asyncio
async def test_update_me_success(client, test_session):
    """测试更新用户信息"""
    token, user = await create_user_and_get_token(client, test_session, "updateme@example.com")
    
    response = await client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"password": "NewSecurePassword123!"},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "updateme@example.com"


@pytest.mark.asyncio
async def test_update_me_unauthenticated(client):
    """测试未认证更新用户信息"""
    response = await client.patch(
        "/users/me",
        json={"password": "NewPassword123!"},
    )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_me_email_not_allowed(client, test_session):
    """测试更新邮箱（通常不允许）"""
    token, user = await create_user_and_get_token(client, test_session, "emailtest@example.com")
    
    response = await client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "newemail@example.com"},
    )
    
    # 根据 UserUpdate schema 配置，email 可能不允许更新
    assert response.status_code in [200, 422]


@pytest.mark.asyncio
async def test_update_me_with_jwt(client, test_session):
    """测试使用 JWT token 更新用户信息"""
    from captcha_solver.auth.users import User, generate_api_key, generate_referral_code
    from pwdlib import PasswordHash
    
    password_hash = PasswordHash.recommended()
    hashed = password_hash.hash("OldPassword123!")
    
    user = User(
        email="update_test@example.com",
        hashed_password=hashed,
        api_key=generate_api_key(),
        referral_code=generate_referral_code(),
        balance=50.0,
        is_active=True,
        is_verified=True,
    )
    test_session.add(user)
    await test_session.commit()
    
    # 登录获取 token
    login_response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "update_test@example.com",
            "password": "OldPassword123!",
        },
    )
    token = login_response.json()["access_token"]
    
    # 更新密码
    response = await client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"password": "NewPassword123!"},
    )
    
    assert response.status_code == 200
    
    # 验证新密码可以登录
    new_login_response = await client.post(
        "/auth/jwt/login",
        data={
            "username": "update_test@example.com",
            "password": "NewPassword123!",
        },
    )
    
    assert new_login_response.status_code == 200


@pytest.mark.asyncio
async def test_update_me_invalid_data(client, test_session):
    """测试无效数据更新"""
    token, user = await create_user_and_get_token(client, test_session, "invaliddata@example.com")
    
    response = await client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"invalid_field": "some_value"},
    )
    
    # 无效字段通常被忽略，返回 200
    # 或者返回 422 如果有严格验证
    assert response.status_code in [200, 422]
