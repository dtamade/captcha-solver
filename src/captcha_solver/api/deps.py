"""API 依赖注入"""

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.users import User
from ..database import get_async_session
from ..domain.errors import InvalidKeyError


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
