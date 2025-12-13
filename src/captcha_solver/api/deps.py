"""API 依赖注入"""

from typing import AsyncGenerator, Optional

from arq import ArqRedis, create_pool
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.users import User
from ..config import settings
from ..database import get_async_session
from ..domain.errors import InvalidKeyError
from ..queue.worker import get_redis_settings

# 全局 Redis 连接池
_arq_redis: Optional[ArqRedis] = None


async def get_user_by_api_key(
    client_key: str,
    session: AsyncSession = Depends(get_async_session),
) -> User:
    """通过 API Key 获取用户"""
    result = await session.execute(
        select(User).where(User.api_key == client_key)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise InvalidKeyError()
    
    if not user.is_active:
        raise InvalidKeyError()
    
    return user


async def verify_api_key(
    client_key: str,
    session: AsyncSession = Depends(get_async_session),
) -> User:
    """验证 API Key 并返回用户 (用于依赖注入)"""
    return await get_user_by_api_key(client_key, session)


async def get_arq_redis() -> ArqRedis:
    """获取 arq Redis 连接"""
    global _arq_redis
    if _arq_redis is None:
        _arq_redis = await create_pool(get_redis_settings())
    return _arq_redis


async def close_arq_redis() -> None:
    """关闭 arq Redis 连接"""
    global _arq_redis
    if _arq_redis:
        await _arq_redis.close()
        _arq_redis = None
