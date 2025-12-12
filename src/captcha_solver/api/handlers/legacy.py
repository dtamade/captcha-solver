"""2captcha 兼容 API 处理器"""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_async_session
from ...domain.errors import BusinessError
from ...domain.models import TaskStatus, TaskType
from ..deps import get_user_by_api_key
from ...services.task_service import TaskService

router = APIRouter()


@router.api_route("/in.php", methods=["GET", "POST"])
async def in_php(
    key: str = Query(..., description="API Key"),
    method: str = Query("userrecaptcha", description="Method"),
    googlekey: str = Query(None, description="Site Key"),
    pageurl: str = Query(None, description="Page URL"),
    invisible: int = Query(0, description="Is invisible"),
    session: AsyncSession = Depends(get_async_session),
) -> PlainTextResponse:
    """2captcha 兼容 - 提交任务"""
    try:
        # 验证 API Key
        user = await get_user_by_api_key(key, session)
        
        # 构建任务数据
        task_data = {
            "type": "RecaptchaV2TaskInvisible" if invisible else "RecaptchaV2Task",
            "websiteURL": pageurl or "",
            "websiteKey": googlekey or "",
        }
        
        # 创建任务
        service = TaskService(session)
        task = await service.create_task(user, task_data)
        
        # TODO: 将任务加入队列处理
        
        return PlainTextResponse(f"OK|{task.id}")
        
    except BusinessError as e:
        return PlainTextResponse(f"ERROR_{e.error.name}")


@router.get("/res.php")
async def res_php(
    key: str = Query(..., description="API Key"),
    action: str = Query("get", description="Action"),
    id: str = Query(None, description="Task ID"),
    session: AsyncSession = Depends(get_async_session),
) -> PlainTextResponse:
    """2captcha 兼容 - 获取结果"""
    try:
        # 验证 API Key
        user = await get_user_by_api_key(key, session)
        
        if action == "getbalance":
            return PlainTextResponse(str(user.balance))
        
        if action == "get" and id:
            # 获取任务结果
            service = TaskService(session)
            task = await service.get_task(id, user)
            
            if task.status == TaskStatus.PENDING or task.status == TaskStatus.PROCESSING:
                return PlainTextResponse("CAPCHA_NOT_READY")
            elif task.status == TaskStatus.READY:
                return PlainTextResponse(f"OK|{task.token}")
            else:
                return PlainTextResponse(f"ERROR_{task.error_code or 'CAPTCHA_UNSOLVABLE'}")
        
        return PlainTextResponse("ERROR_WRONG_ACTION")
        
    except BusinessError as e:
        return PlainTextResponse(f"ERROR_{e.error.name}")
