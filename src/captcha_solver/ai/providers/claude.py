"""Claude AI Provider - Anthropic Vision 识别"""

import base64
import json

import httpx
from loguru import logger

from ...config import settings
from ..base import AIProvider, AIProviderType, ImageAnalysisResult


class ClaudeProvider(AIProvider):
    """Claude Vision 识别提供者"""

    def __init__(self):
        self.api_key = settings.claude_api_key
        self.api_url = "https://api.anthropic.com/v1/messages"
        self._client: httpx.AsyncClient | None = None

    @property
    def provider_type(self) -> AIProviderType:
        return AIProviderType.CLAUDE

    @property
    def is_available(self) -> bool:
        return bool(self.api_key)

    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=60.0,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
            )
        return self._client

    async def analyze_captcha(
        self,
        image_data: bytes,
        target_description: str,
        grid_size: tuple[int, int] = (3, 3),
    ) -> ImageAnalysisResult:
        """使用 Claude Vision 分析验证码图片"""
        try:
            client = await self._get_client()
            
            # 编码图片
            image_base64 = base64.b64encode(image_data).decode()
            
            # 构建提示词
            rows, cols = grid_size
            prompt = f"""This is a {rows}x{cols} grid CAPTCHA image. I need you to identify which cells contain "{target_description}".

The grid cells are numbered from top-left to bottom-right:
- Row 0: cells (0,0), (0,1), (0,2)
- Row 1: cells (1,0), (1,1), (1,2)
- Row 2: cells (2,0), (2,1), (2,2)

Please respond in JSON format only:
{{"target_cells": [[row, col], [row, col], ...], "confidence": 0.0-1.0}}

Only include cells that clearly contain the target object."""

            # 调用 API
            response = await client.post(
                self.api_url,
                json={
                    "model": "claude-3-opus-20240229",
                    "max_tokens": 500,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "image/png",
                                        "data": image_base64,
                                    },
                                },
                                {"type": "text", "text": prompt},
                            ],
                        }
                    ],
                },
            )
            
            if response.status_code != 200:
                logger.error(f"Claude API error: {response.status_code} - {response.text}")
                return ImageAnalysisResult(
                    success=False,
                    target_cells=[],
                    confidence=0.0,
                    error=f"API error: {response.status_code}",
                )
            
            result = response.json()
            content = result["content"][0]["text"]
            
            # 解析 JSON 响应
            try:
                # 提取 JSON 部分
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    data = json.loads(json_str)
                    
                    target_cells = [tuple(cell) for cell in data.get("target_cells", [])]
                    confidence = data.get("confidence", 0.7)
                    
                    return ImageAnalysisResult(
                        success=True,
                        target_cells=target_cells,
                        confidence=confidence,
                        raw_response=result,
                    )
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse Claude response: {content}")
            
            return ImageAnalysisResult(
                success=False,
                target_cells=[],
                confidence=0.0,
                error="Failed to parse response",
                raw_response=result,
            )
            
        except Exception as e:
            logger.exception(f"Claude analysis failed: {e}")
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
        """Claude 不支持图像分割，返回 None"""
        return None
