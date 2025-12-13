"""AI Provider 基类"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class AIProviderType(str, Enum):
    """AI 提供者类型"""
    SAM2 = "sam2"
    SAM3 = "sam3"  # Meta SAM3 API
    OPENAI = "openai"
    CLAUDE = "claude"


@dataclass
class ImageAnalysisResult:
    """图像分析结果"""
    
    # 是否成功
    success: bool
    
    # 目标区域列表 (每个元素为 [row, col] 索引，0-based)
    target_cells: list[tuple[int, int]]
    
    # 置信度 (0-1)
    confidence: float
    
    # 原始响应
    raw_response: dict | None = None
    
    # 错误信息
    error: str | None = None


class AIProvider(ABC):
    """AI 提供者抽象基类"""

    @property
    @abstractmethod
    def provider_type(self) -> AIProviderType:
        """提供者类型"""
        pass

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """是否可用"""
        pass

    @abstractmethod
    async def analyze_captcha(
        self,
        image_data: bytes,
        target_description: str,
        grid_size: tuple[int, int] = (3, 3),
    ) -> ImageAnalysisResult:
        """
        分析验证码图片
        
        Args:
            image_data: 图片二进制数据
            target_description: 目标描述 (如 "traffic lights", "bicycles")
            grid_size: 网格大小 (rows, cols)
            
        Returns:
            ImageAnalysisResult: 分析结果
        """
        pass

    async def segment_image(
        self,
        image_data: bytes,
        target_description: str,
    ) -> bytes | None:
        """
        图像分割 (返回 mask) - 可选实现
        
        Args:
            image_data: 图片二进制数据
            target_description: 目标描述
            
        Returns:
            mask 图片数据，或 None 如果失败
        """
        return None  # 默认不支持
