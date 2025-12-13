"""用户模型与管理器 - FastAPI-Users 集成"""

import secrets
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from fastapi import Depends, Request
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin
from fastapi_users.db import SQLAlchemyBaseUserTableUUID, SQLAlchemyUserDatabase
from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from ..config import settings
from ..database import Base, get_async_session

if TYPE_CHECKING:
    from fastapi_users.authentication import AuthenticationBackend


class User(SQLAlchemyBaseUserTableUUID, Base):
    """用户模型 - 扩展 FastAPI-Users 基础模型"""

    __tablename__ = "user"

    # FastAPI-Users 基础字段 (自动提供):
    # - id: UUID
    # - email: str
    # - hashed_password: str
    # - is_active: bool
    # - is_superuser: bool
    # - is_verified: bool

    # 自定义扩展字段
    api_key: Mapped[str | None] = mapped_column(
        String(100), unique=True, index=True, nullable=True
    )
    balance: Mapped[float] = mapped_column(Float, default=0.0)
    referral_code: Mapped[str | None] = mapped_column(
        String(20), unique=True, nullable=True
    )
    referred_by: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("user.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


def generate_api_key() -> str:
    """生成唯一 API Key"""
    return secrets.token_hex(32)


def generate_referral_code() -> str:
    """生成推荐码"""
    return secrets.token_urlsafe(12)


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    """用户管理器 - 处理用户生命周期回调"""

    reset_password_token_secret = settings.secret_key
    verification_token_secret = settings.secret_key

    async def on_after_register(
        self, user: User, request: Request | None = None
    ) -> None:
        """注册成功后回调 - 生成 API Key 和推荐码"""
        user.api_key = generate_api_key()
        user.referral_code = generate_referral_code()
        await self.user_db.update(user, {"api_key": user.api_key, "referral_code": user.referral_code})
        # TODO: 发送验证邮件
        print(f"User {user.id} registered with api_key: {user.api_key[:8]}...")

    async def on_after_forgot_password(
        self, user: User, token: str, request: Request | None = None
    ) -> None:
        """忘记密码回调 - 发送重置邮件"""
        # TODO: 发送密码重置邮件
        print(f"Password reset requested for user {user.id}. Token: {token[:8]}...")

    async def on_after_request_verify(
        self, user: User, token: str, request: Request | None = None
    ) -> None:
        """请求验证回调 - 发送验证邮件"""
        # TODO: 发送验证邮件
        print(f"Verification requested for user {user.id}. Token: {token[:8]}...")

    async def on_after_login(
        self,
        user: User,
        request: Request | None = None,
        response: None = None,
    ) -> None:
        """登录成功后回调 - 更新最后登录时间"""
        await self.user_db.update(user, {"last_login_at": datetime.now(timezone.utc).replace(tzinfo=None)})


async def get_user_db(
    session: AsyncSession = Depends(get_async_session),
) -> SQLAlchemyUserDatabase:
    """依赖注入 - 获取用户数据库"""
    yield SQLAlchemyUserDatabase(session, User)


async def get_user_manager(
    user_db: SQLAlchemyUserDatabase = Depends(get_user_db),
) -> UserManager:
    """依赖注入 - 获取用户管理器"""
    yield UserManager(user_db)
