"""领域模型 - Task, Transaction, Payment"""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Boolean,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


# ===== 枚举类型 =====


class TaskType(str, enum.Enum):
    """任务类型"""

    RECAPTCHA_V2 = "RecaptchaV2Task"
    RECAPTCHA_V2_INVISIBLE = "RecaptchaV2TaskInvisible"
    RECAPTCHA_V3 = "RecaptchaV3Task"
    HCAPTCHA = "HCaptchaTask"


class TaskStatus(str, enum.Enum):
    """任务状态"""

    PENDING = "pending"  # 等待处理
    PROCESSING = "processing"  # 处理中
    READY = "ready"  # 已完成
    FAILED = "failed"  # 失败


class TransactionType(str, enum.Enum):
    """交易类型"""

    DEPOSIT = "deposit"  # 充值
    DEDUCT = "deduct"  # 扣款
    REFUND = "refund"  # 退款


class PaymentStatus(str, enum.Enum):
    """充值状态"""

    PENDING = "pending"  # 待支付
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 失败
    CANCELLED = "cancelled"  # 已取消


# ===== 模型定义 =====


class Task(Base):
    """验证码任务模型"""

    __tablename__ = "task"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), index=True
    )

    # 任务参数
    type: Mapped[TaskType] = mapped_column(Enum(TaskType))
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)  # URL 模式
    website_key: Mapped[str] = mapped_column(String(100))
    website_domain: Mapped[str | None] = mapped_column(String(500), nullable=True)  # Sitekey 模式
    is_enterprise: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否 Enterprise 版
    is_invisible: Mapped[bool] = mapped_column(Boolean, default=False)

    # 任务状态
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.PENDING
    )
    token: Mapped[str | None] = mapped_column(Text, nullable=True)  # reCAPTCHA tokens can be very long
    cost: Mapped[float] = mapped_column(Float, default=0.0)

    # 错误信息
    error_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    error_desc: Mapped[str | None] = mapped_column(String(500), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # 关系
    user = relationship("User", backref="tasks")


class Transaction(Base):
    """交易记录模型"""

    __tablename__ = "transaction"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), index=True
    )

    # 交易信息
    type: Mapped[TransactionType] = mapped_column(Enum(TransactionType))
    amount: Mapped[float] = mapped_column(Float)
    balance_after: Mapped[float] = mapped_column(Float)

    # 关联信息
    task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # 关系
    user = relationship("User", backref="transactions")


class Payment(Base):
    """充值记录模型"""

    __tablename__ = "payment"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), index=True
    )

    # 充值信息
    amount: Mapped[float] = mapped_column(Float)
    bonus_amount: Mapped[float] = mapped_column(Float, default=0.0)
    payment_method: Mapped[str] = mapped_column(String(50))

    # 支付状态
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), default=PaymentStatus.PENDING
    )
    external_payment_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payment_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # 关系
    user = relationship("User", backref="payments")
