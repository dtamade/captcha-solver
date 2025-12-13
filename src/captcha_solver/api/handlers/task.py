"""任务 API 处理器"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from arq import ArqRedis
from loguru import logger

from ...database import get_async_session
from ...domain.errors import BusinessError, Errors
from ...domain.models import TaskStatus
from ...domain.schemas import (
    CreateTaskRequest,
    CreateTaskResponse,
    GetTaskResultRequest,
    GetTaskResultResponse,
    ReportIncorrectRequest,
    ReportIncorrectResponse,
)
from ..deps import get_user_by_api_key, get_arq_redis
from ...services.task_service import TaskService

router = APIRouter()


@router.post("/createTask", response_model=CreateTaskResponse)
async def create_task(
    request: CreateTaskRequest,
    session: AsyncSession = Depends(get_async_session),
    redis: ArqRedis = Depends(get_arq_redis),
) -> CreateTaskResponse:
    """创建验证码识别任务"""
    try:
        # 验证 API Key
        user = await get_user_by_api_key(request.clientKey, session)
        
        # 创建任务
        service = TaskService(session)
        task = await service.create_task(user, request.task)
        
        # 将任务加入队列
        await redis.enqueue_job("solve_captcha_task", task.id)
        logger.info(f"Task {task.id} enqueued")
        
        return CreateTaskResponse(
            errorId=0,
            taskId=task.id,
        )
    except BusinessError as e:
        return CreateTaskResponse(
            errorId=e.error.code,
            errorCode=e.error.name,
            errorDescription=e.detail,
        )


@router.post("/getTaskResult", response_model=GetTaskResultResponse)
async def get_task_result(
    request: GetTaskResultRequest,
    session: AsyncSession = Depends(get_async_session),
) -> GetTaskResultResponse:
    """获取任务结果"""
    try:
        # 验证 API Key
        user = await get_user_by_api_key(request.clientKey, session)
        
        # 获取任务
        service = TaskService(session)
        task = await service.get_task(request.taskId, user)
        
        # 根据状态返回结果
        if task.status == TaskStatus.PENDING or task.status == TaskStatus.PROCESSING:
            return GetTaskResultResponse(
                errorId=0,
                status="processing",
            )
        elif task.status == TaskStatus.READY:
            return GetTaskResultResponse(
                errorId=0,
                status="ready",
                solution={"gRecaptchaResponse": task.token},
                cost=task.cost,
                createTime=int(task.created_at.timestamp()) if task.created_at else None,
                endTime=int(task.completed_at.timestamp()) if task.completed_at else None,
            )
        else:  # FAILED
            error = Errors.TASK_UNSOLVABLE
            return GetTaskResultResponse(
                errorId=error.code,
                errorCode=task.error_code or error.name,
                errorDescription=task.error_desc or error.description,
            )
    except BusinessError as e:
        return GetTaskResultResponse(
            errorId=e.error.code,
            errorCode=e.error.name,
            errorDescription=e.detail,
        )


@router.post("/reportIncorrect", response_model=ReportIncorrectResponse)
async def report_incorrect(
    request: ReportIncorrectRequest,
    session: AsyncSession = Depends(get_async_session),
) -> ReportIncorrectResponse:
    """报告错误结果 (退款)"""
    try:
        # 验证 API Key
        user = await get_user_by_api_key(request.clientKey, session)
        
        # 获取任务
        service = TaskService(session)
        task = await service.get_task(request.taskId, user)
        
        # 尝试退款
        success = await service.refund_task(task)
        
        return ReportIncorrectResponse(
            errorId=0,
            status="success" if success else "already_refunded",
        )
    except BusinessError as e:
        return ReportIncorrectResponse(
            errorId=e.error.code,
            errorCode=e.error.name,
            errorDescription=e.detail,
        )
