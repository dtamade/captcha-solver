"""认证后端 - JWT 配置"""

from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)

from ..config import settings


# Bearer Token 传输方式
bearer_transport = BearerTransport(tokenUrl="auth/jwt/login")


def get_jwt_strategy() -> JWTStrategy:
    """获取 JWT 策略"""
    return JWTStrategy(
        secret=settings.secret_key,
        lifetime_seconds=3600 * 24 * 7,  # 7 天有效期
    )


# JWT 认证后端
auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)
