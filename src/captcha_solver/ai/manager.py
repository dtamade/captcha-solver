"""AI Manager - 提供者编排"""

from loguru import logger

from ..config import settings
from .base import AIProvider, AIProviderType, ImageAnalysisResult


class AIManager:
    """AI 管理器 - 负责选择和调用 AI 提供者"""

    def __init__(self):
        self._providers: dict[AIProviderType, AIProvider] = {}
        self._priority: list[AIProviderType] = []

    def register_provider(
        self,
        provider: AIProvider,
        priority: int = 0,
    ) -> None:
        """注册 AI 提供者"""
        self._providers[provider.provider_type] = provider
        
        # 按优先级插入
        if priority >= len(self._priority):
            self._priority.append(provider.provider_type)
        else:
            self._priority.insert(priority, provider.provider_type)
        
        logger.info(f"Registered AI provider: {provider.provider_type.value}")

    def get_provider(self, provider_type: AIProviderType) -> AIProvider | None:
        """获取指定类型的提供者"""
        return self._providers.get(provider_type)

    def get_available_providers(self) -> list[AIProvider]:
        """获取所有可用的提供者 (按优先级排序)"""
        return [
            self._providers[pt]
            for pt in self._priority
            if pt in self._providers and self._providers[pt].is_available
        ]

    async def analyze_captcha(
        self,
        image_data: bytes,
        target_description: str,
        grid_size: tuple[int, int] = (3, 3),
        preferred_provider: AIProviderType | None = None,
    ) -> ImageAnalysisResult:
        """
        分析验证码 (自动选择提供者)
        
        按优先级尝试各个提供者，直到成功或全部失败。
        """
        providers = self.get_available_providers()
        
        if not providers:
            return ImageAnalysisResult(
                success=False,
                target_cells=[],
                confidence=0.0,
                error="No AI providers available",
            )
        
        # 如果指定了首选提供者，将其移到最前面
        if preferred_provider and preferred_provider in self._providers:
            provider = self._providers[preferred_provider]
            if provider.is_available:
                providers = [provider] + [p for p in providers if p != provider]
        
        # 依次尝试各提供者
        last_error = None
        for provider in providers:
            try:
                logger.debug(f"Trying AI provider: {provider.provider_type.value}")
                result = await provider.analyze_captcha(
                    image_data, target_description, grid_size
                )
                
                if result.success:
                    logger.info(
                        f"Captcha analyzed by {provider.provider_type.value}, "
                        f"confidence={result.confidence:.2f}, "
                        f"cells={result.target_cells}"
                    )
                    return result
                
                last_error = result.error
                
            except Exception as e:
                logger.warning(f"AI provider {provider.provider_type.value} failed: {e}")
                last_error = str(e)
        
        return ImageAnalysisResult(
            success=False,
            target_cells=[],
            confidence=0.0,
            error=last_error or "All providers failed",
        )


# 全局 AI 管理器实例
_ai_manager: AIManager | None = None


async def get_ai_manager() -> AIManager:
    """获取全局 AI 管理器"""
    global _ai_manager
    
    if _ai_manager is None:
        _ai_manager = AIManager()
        
        # 注册提供者 (按优先级)
        # 1. SAM3 (主力 - Meta 在线 API)
        if settings.sam3_enabled:
            from .providers.sam3 import SAM3Provider
            _ai_manager.register_provider(SAM3Provider(), priority=0)
        
        # 2. SAM2 (备选 - 本地部署)
        if settings.sam2_enabled:
            from .providers.sam2 import SAM2Provider
            _ai_manager.register_provider(SAM2Provider(), priority=1)
        
        # 3. OpenAI (备选)
        if settings.openai_api_key:
            from .providers.openai import OpenAIProvider
            _ai_manager.register_provider(OpenAIProvider(), priority=2)
        
        # 4. Claude (备选)
        if settings.claude_api_key:
            from .providers.claude import ClaudeProvider
            _ai_manager.register_provider(ClaudeProvider(), priority=3)
    
    return _ai_manager
