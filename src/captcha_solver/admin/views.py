"""SQLAdmin 管理视图"""

from sqladmin import ModelView

from ..auth.users import User
from ..domain.models import Payment, Task, Transaction


class UserAdmin(ModelView, model=User):
    """用户管理视图"""

    name = "用户"
    name_plural = "用户管理"
    icon = "fa-solid fa-user"

    # 列表页显示字段
    column_list = [
        User.id,
        User.email,
        User.balance,
        User.is_active,
        User.is_superuser,
        User.is_verified,
        User.created_at,
        User.last_login_at,
    ]

    # 详情页显示字段
    column_details_list = [
        User.id,
        User.email,
        User.api_key,
        User.balance,
        User.referral_code,
        User.referred_by,
        User.is_active,
        User.is_superuser,
        User.is_verified,
        User.created_at,
        User.last_login_at,
    ]

    # 可搜索字段
    column_searchable_list = [User.email, User.api_key, User.referral_code]

    # 可排序字段
    column_sortable_list = [User.email, User.balance, User.created_at]

    # 可筛选字段
    column_filters = [User.is_active, User.is_superuser, User.is_verified]

    # 权限控制
    can_create = True
    can_edit = True
    can_delete = False  # 禁止删除用户
    can_view_details = True

    # 表单中排除的字段
    form_excluded_columns = [
        User.hashed_password,
        User.tasks,
        User.transactions,
        User.payments,
    ]


class TaskAdmin(ModelView, model=Task):
    """任务管理视图"""

    name = "任务"
    name_plural = "任务管理"
    icon = "fa-solid fa-tasks"

    # 列表页显示字段
    column_list = [
        Task.id,
        Task.user_id,
        Task.type,
        Task.status,
        Task.cost,
        Task.created_at,
        Task.completed_at,
    ]

    # 详情页显示字段
    column_details_list = [
        Task.id,
        Task.user_id,
        Task.type,
        Task.website_url,
        Task.website_key,
        Task.is_invisible,
        Task.status,
        Task.token,
        Task.cost,
        Task.error_code,
        Task.error_desc,
        Task.retry_count,
        Task.created_at,
        Task.started_at,
        Task.completed_at,
    ]

    # 可搜索字段
    column_searchable_list = [Task.id, Task.website_url, Task.website_key]

    # 可排序字段
    column_sortable_list = [Task.created_at, Task.status, Task.cost]

    # 可筛选字段
    column_filters = [Task.type, Task.status]

    # 权限控制 - 只读
    can_create = False
    can_edit = False
    can_delete = False
    can_view_details = True


class TransactionAdmin(ModelView, model=Transaction):
    """交易记录管理视图"""

    name = "交易"
    name_plural = "交易记录"
    icon = "fa-solid fa-exchange-alt"

    # 列表页显示字段
    column_list = [
        Transaction.id,
        Transaction.user_id,
        Transaction.type,
        Transaction.amount,
        Transaction.balance_after,
        Transaction.created_at,
    ]

    # 详情页显示字段
    column_details_list = [
        Transaction.id,
        Transaction.user_id,
        Transaction.type,
        Transaction.amount,
        Transaction.balance_after,
        Transaction.task_id,
        Transaction.description,
        Transaction.created_at,
    ]

    # 可搜索字段
    column_searchable_list = [Transaction.task_id, Transaction.description]

    # 可排序字段
    column_sortable_list = [Transaction.created_at, Transaction.amount]

    # 可筛选字段
    column_filters = [Transaction.type]

    # 权限控制 - 只读
    can_create = False
    can_edit = False
    can_delete = False
    can_view_details = True


class PaymentAdmin(ModelView, model=Payment):
    """充值记录管理视图"""

    name = "充值"
    name_plural = "充值记录"
    icon = "fa-solid fa-credit-card"

    # 列表页显示字段
    column_list = [
        Payment.id,
        Payment.user_id,
        Payment.amount,
        Payment.bonus_amount,
        Payment.payment_method,
        Payment.status,
        Payment.created_at,
    ]

    # 详情页显示字段
    column_details_list = [
        Payment.id,
        Payment.user_id,
        Payment.amount,
        Payment.bonus_amount,
        Payment.payment_method,
        Payment.status,
        Payment.external_payment_id,
        Payment.payment_url,
        Payment.created_at,
        Payment.completed_at,
        Payment.expires_at,
    ]

    # 可搜索字段
    column_searchable_list = [Payment.id, Payment.external_payment_id]

    # 可排序字段
    column_sortable_list = [Payment.created_at, Payment.amount, Payment.status]

    # 可筛选字段
    column_filters = [Payment.status, Payment.payment_method]

    # 权限控制 - 可编辑状态
    can_create = False
    can_edit = True
    can_delete = False
    can_view_details = True

    # 只允许编辑状态字段
    form_columns = [Payment.status]
