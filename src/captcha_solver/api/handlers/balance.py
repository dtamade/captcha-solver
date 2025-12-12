"""余额 API 处理器"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_async_session
from ...domain.errors import BusinessError
from ...domain.schemas import GetBalanceRequest, GetBalanceResponse
from ..deps import get_user_by_api_key

router = APIRouter()


@router.post("/getBalance", response_model=GetBalanceResponse)
async def get_balance(
    request: GetBalanceRequest,
    session: AsyncSession = Depends(get_async_session),
) -> GetBalanceResponse:
    """获取账户余额"""
    try:
        # 验证 API Key
        user = await get_user_by_api_key(request.clientKey, session)
        
        return GetBalanceResponse(
            errorId=0,
            balance=user.balance,
        )
    except BusinessError as e:
        return GetBalanceResponse(
            errorId=e.error.code,
            errorCode=e.error.name,
            errorDescription=e.detail,
        )
