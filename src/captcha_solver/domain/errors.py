"""业务错误定义"""

from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ErrorCode:
    """错误码定义"""

    code: int
    name: str
    description: str


class Errors:
    """错误码常量"""

    # 成功
    SUCCESS = ErrorCode(0, "SUCCESS", "成功")

    # 参数错误 (1-9)
    MISSING_PARAM = ErrorCode(1, "ERROR_MISSING_PARAM", "缺少必要参数")
    KEY_NOT_EXIST = ErrorCode(2, "ERROR_KEY_DOES_NOT_EXIST", "API Key 无效")
    INVALID_TASK_TYPE = ErrorCode(3, "ERROR_INVALID_TASK_TYPE", "不支持的任务类型")

    # 余额错误 (10-19)
    ZERO_BALANCE = ErrorCode(10, "ERROR_ZERO_BALANCE", "余额不足")

    # 任务错误 (12, 20-29)
    NO_SUCH_TASK = ErrorCode(12, "ERROR_NO_SUCH_CAPTCHA_ID", "任务不存在")
    TASK_UNSOLVABLE = ErrorCode(21, "ERROR_CAPTCHA_UNSOLVABLE", "验证码无法识别")

    # 验证错误 (30-39)
    INVALID_URL = ErrorCode(30, "ERROR_INVALID_URL", "无效的网站 URL")
    INVALID_KEY = ErrorCode(31, "ERROR_INVALID_KEY", "无效的 site key")

    # 系统错误 (99)
    INTERNAL_ERROR = ErrorCode(99, "ERROR_INTERNAL", "内部错误")

    @classmethod
    def get_response(cls, error: ErrorCode, **extra) -> dict:
        """生成错误响应"""
        response = {
            "errorId": error.code,
            "errorCode": error.name if error.code != 0 else None,
            "errorDescription": error.description if error.code != 0 else None,
        }
        response.update(extra)
        return response


class BusinessError(Exception):
    """业务异常基类"""

    def __init__(self, error: ErrorCode, detail: str | None = None):
        self.error = error
        self.detail = detail or error.description
        super().__init__(self.detail)

    def to_response(self) -> dict:
        """转换为 API 响应"""
        return Errors.get_response(self.error)


class MissingParamError(BusinessError):
    """缺少参数异常"""

    def __init__(self, param_name: str):
        super().__init__(Errors.MISSING_PARAM, f"缺少参数: {param_name}")


class InvalidKeyError(BusinessError):
    """无效 API Key 异常"""

    def __init__(self):
        super().__init__(Errors.KEY_NOT_EXIST)


class ZeroBalanceError(BusinessError):
    """余额不足异常"""

    def __init__(self):
        super().__init__(Errors.ZERO_BALANCE)


class TaskNotFoundError(BusinessError):
    """任务不存在异常"""

    def __init__(self, task_id: str):
        super().__init__(Errors.NO_SUCH_TASK, f"任务不存在: {task_id}")


class TaskUnsolvableError(BusinessError):
    """验证码无法识别异常"""

    def __init__(self, reason: str | None = None):
        super().__init__(Errors.TASK_UNSOLVABLE, reason)


class InvalidTaskTypeError(BusinessError):
    """无效任务类型异常"""

    def __init__(self, task_type: str):
        super().__init__(Errors.INVALID_TASK_TYPE, f"不支持的任务类型: {task_type}")
