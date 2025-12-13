"""任务服务 - 业务逻辑层"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.users import User
from ..config import settings
from ..domain.models import (
    Task,
    TaskStatus,
    TaskType,
    Transaction,
    TransactionType,
)
from ..domain.errors import (
    InvalidTaskTypeError,
    TaskNotFoundError,
    ZeroBalanceError,
)


# 支持的任务类型映射
TASK_TYPE_MAP = {
    "RecaptchaV2Task": TaskType.RECAPTCHA_V2,
    "RecaptchaV2TaskProxyless": TaskType.RECAPTCHA_V2,
    "RecaptchaV2TaskInvisible": TaskType.RECAPTCHA_V2_INVISIBLE,
    "RecaptchaV3Task": TaskType.RECAPTCHA_V3,
    "RecaptchaV3TaskProxyless": TaskType.RECAPTCHA_V3,
    "HCaptchaTask": TaskType.HCAPTCHA,
    "HCaptchaTaskProxyless": TaskType.HCAPTCHA,
}


class TaskService:
    """任务服务"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(
        self,
        user: User,
        task_data: dict,
    ) -> Task:
        """创建验证码识别任务"""
        # 解析任务类型
        task_type_str = task_data.get("type")
        if not task_type_str or task_type_str not in TASK_TYPE_MAP:
            raise InvalidTaskTypeError(task_type_str or "unknown")
        
        task_type = TASK_TYPE_MAP[task_type_str]
        
        # 检查余额
        if user.balance < settings.price_per_task:
            raise ZeroBalanceError()
        
        # 创建任务
        # 支持两种模式：
        # 1. URL 模式：传入 websiteURL
        # 2. Sitekey 模式：传入 websiteDomain + isEnterprise
        task = Task(
            id=str(uuid.uuid4()),
            user_id=user.id,
            type=task_type,
            website_url=task_data.get("websiteURL"),  # URL 模式
            website_key=task_data.get("websiteKey", ""),
            website_domain=task_data.get("websiteDomain"),  # Sitekey 模式
            is_enterprise=task_data.get("isEnterprise", False),
            is_invisible="Invisible" in task_type_str,
            status=TaskStatus.PENDING,
        )
        
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        
        return task

    async def get_task(self, task_id: str, user: User) -> Task:
        """获取任务详情"""
        result = await self.session.execute(
            select(Task).where(Task.id == task_id, Task.user_id == user.id)
        )
        task = result.scalar_one_or_none()
        
        if not task:
            raise TaskNotFoundError(task_id)
        
        return task

    async def complete_task(
        self,
        task: Task,
        token: str,
    ) -> None:
        """完成任务并扣费"""
        task.status = TaskStatus.READY
        task.token = token
        task.cost = settings.price_per_task
        task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # 扣除余额
        user = await self.session.get(User, task.user_id)
        if user:
            user.balance -= task.cost
            
            # 记录交易
            transaction = Transaction(
                user_id=user.id,
                type=TransactionType.DEDUCT,
                amount=-task.cost,
                balance_after=user.balance,
                task_id=task.id,
                description=f"Task {task.id[:8]}...",
            )
            self.session.add(transaction)
        
        await self.session.commit()

    async def fail_task(
        self,
        task: Task,
        error_code: str,
        error_desc: str,
    ) -> None:
        """标记任务失败"""
        task.status = TaskStatus.FAILED
        task.error_code = error_code
        task.error_desc = error_desc
        task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        
        await self.session.commit()

    async def refund_task(self, task: Task) -> bool:
        """退款 (报告错误时)"""
        if task.status != TaskStatus.READY or task.cost <= 0:
            return False
        
        user = await self.session.get(User, task.user_id)
        if not user:
            return False
        
        # 退还余额
        user.balance += task.cost
        
        # 记录交易
        transaction = Transaction(
            user_id=user.id,
            type=TransactionType.REFUND,
            amount=task.cost,
            balance_after=user.balance,
            task_id=task.id,
            description=f"Refund for task {task.id[:8]}...",
        )
        self.session.add(transaction)
        
        await self.session.commit()
        return True


async def get_task_service(
    session: AsyncSession,
) -> TaskService:
    """获取任务服务实例"""
    return TaskService(session)
