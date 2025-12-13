"""验证码求解策略基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from playwright.async_api import Page

if TYPE_CHECKING:
    from ..ai.base import AIProviderType


class CaptchaType(str, Enum):
    """验证码类型"""
    RECAPTCHA_V2 = "recaptcha_v2"
    RECAPTCHA_V2_INVISIBLE = "recaptcha_v2_invisible"
    RECAPTCHA_V3 = "recaptcha_v3"
    HCAPTCHA = "hcaptcha"


@dataclass
class SolveResult:
    """求解结果"""
    
    # 是否成功
    success: bool
    
    # 验证码 token
    token: str | None = None
    
    # 错误码
    error_code: str | None = None
    
    # 错误描述
    error_desc: str | None = None
    
    # 重试次数
    retry_count: int = 0


class CaptchaSolver(ABC):
    """验证码求解器抽象基类"""

    @property
    @abstractmethod
    def captcha_type(self) -> CaptchaType:
        """支持的验证码类型"""
        pass

    @property
    @abstractmethod
    def max_retries(self) -> int:
        """最大重试次数"""
        pass

    @abstractmethod
    async def detect(self, page: Page) -> bool:
        """
        检测页面是否包含此类型的验证码
        
        Args:
            page: Playwright 页面对象
            
        Returns:
            bool: 是否检测到验证码
        """
        pass

    @abstractmethod
    async def solve(
        self,
        page: Page,
        website_url: str,
        website_key: str,
        preferred_ai_provider: "AIProviderType | None" = None,
    ) -> SolveResult:
        """
        求解验证码
        
        Args:
            page: Playwright 页面对象
            website_url: 目标网站 URL
            website_key: 网站 site key
            preferred_ai_provider: 首选 AI 提供者
            
        Returns:
            SolveResult: 求解结果
        """
        pass

    async def get_token(self, page: Page) -> str | None:
        """
        从页面获取验证码 token
        
        Args:
            page: Playwright 页面对象
            
        Returns:
            str | None: token 或 None
        """
        try:
            # 尝试从 textarea 获取 g-recaptcha-response
            token = await page.evaluate("""
                () => {
                    const textarea = document.querySelector('textarea[name="g-recaptcha-response"]');
                    return textarea ? textarea.value : null;
                }
            """)
            return token if token else None
        except Exception:
            return None
