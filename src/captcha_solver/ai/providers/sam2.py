"""SAM2 AI Provider - Meta 图像分割模型"""

import base64

import httpx
from loguru import logger

from ...config import settings
from ..base import AIProvider, AIProviderType, ImageAnalysisResult


class SAM2Provider(AIProvider):
    """SAM2 图像分割提供者"""

    def __init__(self):
        self.api_url = settings.sam2_api_url or "https://aidemos.meta.com"
        self._client: httpx.AsyncClient | None = None

    @property
    def provider_type(self) -> AIProviderType:
        return AIProviderType.SAM2

    @property
    def is_available(self) -> bool:
        return settings.sam2_enabled and bool(self.api_url)

    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=30.0)
        return self._client

    async def analyze_captcha(
        self,
        image_data: bytes,
        target_description: str,
        grid_size: tuple[int, int] = (3, 3),
    ) -> ImageAnalysisResult:
        """分析验证码图片"""
        try:
            # 获取分割 mask
            mask = await self.segment_image(image_data, target_description)
            
            if mask is None:
                return ImageAnalysisResult(
                    success=False,
                    target_cells=[],
                    confidence=0.0,
                    error="Failed to segment image",
                )
            
            # 分析 mask，确定哪些格子包含目标
            target_cells = self._analyze_mask(mask, grid_size)
            
            return ImageAnalysisResult(
                success=True,
                target_cells=target_cells,
                confidence=0.8,  # SAM2 通常有较高置信度
            )
            
        except Exception as e:
            logger.exception(f"SAM2 analysis failed: {e}")
            return ImageAnalysisResult(
                success=False,
                target_cells=[],
                confidence=0.0,
                error=str(e),
            )

    async def segment_image(
        self,
        image_data: bytes,
        target_description: str,
    ) -> bytes | None:
        """调用 SAM2 API 进行图像分割"""
        try:
            client = await self._get_client()
            
            # 准备请求数据
            image_base64 = base64.b64encode(image_data).decode()
            
            # 注意: 这是示例 API 调用，实际 SAM2 API 可能不同
            # TODO: 根据实际 SAM2 部署调整 API 调用方式
            response = await client.post(
                f"{self.api_url}/api/segment",
                json={
                    "image": image_base64,
                    "prompt": target_description,
                },
            )
            
            if response.status_code != 200:
                logger.error(f"SAM2 API error: {response.status_code}")
                return None
            
            result = response.json()
            
            # 解码返回的 mask
            if "mask" in result:
                return base64.b64decode(result["mask"])
            
            return None
            
        except Exception as e:
            logger.exception(f"SAM2 segment failed: {e}")
            return None

    def _analyze_mask(
        self,
        mask_data: bytes,
        grid_size: tuple[int, int],
    ) -> list[tuple[int, int]]:
        """分析 mask，确定目标所在的格子"""
        try:
            # 这里需要图像处理库 (如 PIL 或 OpenCV)
            # 简化示例: 假设 mask 是灰度图，计算每个格子的平均值
            
            from PIL import Image
            import io
            
            img = Image.open(io.BytesIO(mask_data))
            width, height = img.size
            rows, cols = grid_size
            
            cell_width = width // cols
            cell_height = height // rows
            
            target_cells = []
            
            for row in range(rows):
                for col in range(cols):
                    # 提取格子区域
                    left = col * cell_width
                    top = row * cell_height
                    right = left + cell_width
                    bottom = top + cell_height
                    
                    cell = img.crop((left, top, right, bottom))
                    
                    # 计算格子中白色像素的比例
                    cell_data = list(cell.getdata())
                    if isinstance(cell_data[0], tuple):
                        # RGB 图像
                        white_count = sum(1 for p in cell_data if sum(p[:3]) > 600)
                    else:
                        # 灰度图像
                        white_count = sum(1 for p in cell_data if p > 200)
                    
                    ratio = white_count / len(cell_data)
                    
                    # 如果超过阈值，认为这个格子包含目标
                    if ratio > 0.3:
                        target_cells.append((row, col))
            
            return target_cells
            
        except Exception as e:
            logger.exception(f"Mask analysis failed: {e}")
            return []
