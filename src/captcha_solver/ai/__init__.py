"""AI 集成模块"""

from .base import AIProvider, AIProviderType, ImageAnalysisResult
from .manager import AIManager, get_ai_manager

__all__ = [
    "AIProvider",
    "AIProviderType",
    "ImageAnalysisResult",
    "AIManager",
    "get_ai_manager",
]
