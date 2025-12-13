"""API 请求/响应 Schema"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .models import PaymentStatus, TaskStatus, TaskType, TransactionType


# ===== 任务相关 Schema =====


class CreateTaskRequest(BaseModel):
    """创建任务请求"""

    clientKey: str = Field(..., description="API Key")
    task: dict = Field(..., description="任务参数")


class CreateTaskResponse(BaseModel):
    """创建任务响应"""

    errorId: int = 0
    errorCode: str | None = None
    errorDescription: str | None = None
    taskId: str | None = None


class GetTaskResultRequest(BaseModel):
    """获取任务结果请求"""

    clientKey: str = Field(..., description="API Key")
    taskId: str = Field(..., description="任务 ID")


class GetTaskResultResponse(BaseModel):
    """获取任务结果响应"""

    errorId: int = 0
    errorCode: str | None = None
    errorDescription: str | None = None
    status: str | None = None  # "processing" | "ready"
    solution: dict | None = None
    cost: float | None = None
    createTime: int | None = None  # Unix timestamp
    endTime: int | None = None


# ===== 余额相关 Schema =====


class GetBalanceRequest(BaseModel):
    """获取余额请求"""

    clientKey: str = Field(..., description="API Key")


class GetBalanceResponse(BaseModel):
    """获取余额响应"""

    errorId: int = 0
    errorCode: str | None = None
    errorDescription: str | None = None
    balance: float | None = None


# ===== 报告错误 Schema =====


class ReportIncorrectRequest(BaseModel):
    """报告错误请求"""

    clientKey: str = Field(..., description="API Key")
    taskId: str = Field(..., description="任务 ID")


class ReportIncorrectResponse(BaseModel):
    """报告错误响应"""

    errorId: int = 0
    errorCode: str | None = None
    errorDescription: str | None = None
    status: str | None = None


# ===== 充值相关 Schema =====


class CreatePaymentRequest(BaseModel):
    """创建充值请求"""

    amount: float = Field(..., gt=0, description="充值金额")
    payment_method: str = Field(default="stripe", description="支付方式")


class CreatePaymentResponse(BaseModel):
    """创建充值响应"""

    payment_id: str
    payment_url: str
    amount: float
    bonus_amount: float
    expires_at: datetime | None


class PaymentStatusResponse(BaseModel):
    """充值状态响应"""

    payment_id: str
    status: PaymentStatus
    amount: float
    bonus_amount: float
    created_at: datetime
    completed_at: datetime | None


# ===== 用户相关 Schema =====


class UserStatsResponse(BaseModel):
    """用户统计响应"""

    total_tasks: int
    successful_tasks: int
    failed_tasks: int
    total_spent: float
    total_deposited: float


class TransactionResponse(BaseModel):
    """交易记录响应"""

    id: int
    type: TransactionType
    amount: float
    balance_after: float
    task_id: str | None
    description: str | None
    created_at: datetime


class TaskResponse(BaseModel):
    """任务详情响应"""

    id: str
    type: TaskType
    website_url: str | None
    website_key: str
    website_domain: str | None = None
    is_enterprise: bool = False
    status: TaskStatus
    cost: float
    error_code: str | None
    created_at: datetime
    completed_at: datetime | None


# ===== 通用响应 =====


class APIResponse(BaseModel):
    """通用 API 响应"""

    errorId: int = 0
    errorCode: str | None = None
    errorDescription: str | None = None
    data: Any | None = None
