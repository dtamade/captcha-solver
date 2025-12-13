"""SAM3 AI Provider - Meta Segment Anything 3 API

基于 Meta SAM3 在线 API 的图像分割提供者。
通过调用 aidemos.meta.com 的 GraphQL API 实现图像分割。
"""

import base64
import io
import json
import os
import re
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from loguru import logger

from ...config import settings
from ..base import AIProvider, AIProviderType, ImageAnalysisResult

try:
    from PIL import Image
    import numpy as np
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


@dataclass
class SegmentationResult:
    """分割结果"""
    frame_index: int
    mask_bboxes: list[dict[str, Any]]
    image_masks: list[dict[str, Any]]
    
    @property
    def object_count(self) -> int:
        return len(self.mask_bboxes)
    
    def get_mask_image(self, index: int = 0) -> bytes | None:
        """获取 mask 图像二进制数据"""
        if index < len(self.image_masks):
            mask_data = self.image_masks[index].get('data')
            if mask_data:
                return base64.b64decode(mask_data)
        return None
    
    def get_mask_array(self, index: int = 0) -> "np.ndarray | None":
        """获取 mask 为 numpy 数组"""
        if not HAS_PIL:
            return None
        mask_bytes = self.get_mask_image(index)
        if mask_bytes:
            img = Image.open(io.BytesIO(mask_bytes))
            arr = np.array(img)
            if len(arr.shape) == 3:
                return arr[:, :, 0]
            return arr
        return None


class SAM3Client:
    """Meta SAM3 API 客户端"""
    
    BASE_URL = "https://aidemos.meta.com"
    EDITOR_URL = f"{BASE_URL}/segment-anything/editor/segment-image"
    GRAPHQL_URL = f"{BASE_URL}/api/graphql/"
    
    DEFAULT_DOC_IDS = {
        "useSAMUploadMediaMutation": "24602208389389307",
        "SAMFBIDMediaQuery": "24885055384519182",
        "SAM3ModelStartSessionMutation": "9374262336011427",
        "SAM3ModelResetSessionMutation": "24120183724232521",
        "SAM3EditorContextProviderSessionQuery": "24277756485213020",
        "SAM3ModelAddPromptMutation": "25656313477293937",
        "useSAM3VideoEffectsMutation": "24293591363643271",
    }
    
    MIME_TYPES = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    
    def __init__(
        self,
        verify_ssl: bool | None = None,
        model_version: str = "DENSE_TRACKING",
        proxy: str | None = None,
        timeout: float = 60.0,
    ):
        # 从项目配置获取设置
        self.verify_ssl = verify_ssl if verify_ssl is not None else settings.sam3_verify_ssl
        self.model_version = model_version
        self.timeout = timeout
        # 代理配置: 传入参数 > 项目配置
        self.proxy = proxy if proxy is not None else settings.sam3_proxy
        
        # 会话状态
        self.lsd: str | None = None
        self.jazoest: str | None = None
        self.hsi: str | None = None
        self.hs: str | None = None
        self.asbd_id: str | None = None
        self.session_state: str | None = None
        self.rev: str | None = None
        self.spin_b: str | None = None
        self.spin_t: str | None = None
        self.doc_ids: dict[str, str] = {}
        
        # 媒体状态
        self.media_id: str | None = None
        self.file_id: str | None = None
        self.session_id: str | None = None
        self.req_counter: int = 0
        
        # HTTP 客户端
        self._client: httpx.AsyncClient | None = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._client is None:
            # httpx 0.24+ 使用 proxy 参数而非 proxies
            client_kwargs = {
                "timeout": self.timeout,
                "verify": self.verify_ssl,
                "headers": {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    "Accept": "*/*",
                    "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
                    "sec-ch-ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
                    "sec-ch-ua-mobile": "?0",
                    "sec-ch-ua-platform": '"Windows"',
                },
            }
            if self.proxy:
                client_kwargs["proxy"] = self.proxy
            self._client = httpx.AsyncClient(**client_kwargs)
        return self._client
    
    def _get_mime_type(self, filepath: Path) -> str:
        ext = filepath.suffix.lower()
        return self.MIME_TYPES.get(ext, "application/octet-stream")
    
    def _get_doc_id(self, friendly_name: str) -> str:
        if friendly_name in self.doc_ids:
            return self.doc_ids[friendly_name]
        if friendly_name in self.DEFAULT_DOC_IDS:
            return self.DEFAULT_DOC_IDS[friendly_name]
        raise ValueError(f"Unknown GraphQL operation: {friendly_name}")
    
    def _extract_tokens_from_html(self, html: str) -> bool:
        """从 HTML 提取必要的 token"""
        # LSD token
        lsd_patterns = [
            r'"LSD",\[\],\{"token":"([^"]+)"\}',
            r'name="lsd"\s+value="([^"]+)"',
            r'"lsd":"([^"]+)"',
            r'lsd=([A-Za-z0-9_-]+)',
        ]
        for pattern in lsd_patterns:
            match = re.search(pattern, html)
            if match:
                self.lsd = match.group(1)
                break
        
        # jazoest
        jazoest_patterns = [
            r'name="jazoest"\s+value="([^"]+)"',
            r'"jazoest":"?(\d+)"?',
            r'jazoest=(\d+)',
        ]
        for pattern in jazoest_patterns:
            match = re.search(pattern, html)
            if match:
                self.jazoest = match.group(1)
                break
        if not self.jazoest:
            self.jazoest = "2939"
        
        # hsi
        hsi_match = re.search(r'"hsi":"(\d+)"', html)
        if hsi_match:
            self.hsi = hsi_match.group(1)
        
        # hs
        hs_patterns = [
            r'"haste_session":"([^"]+)"',
            r'__hs=([^&"]+)',
            r'"hs":"([^"]+)"',
        ]
        for pattern in hs_patterns:
            match = re.search(pattern, html)
            if match:
                self.hs = match.group(1)
                break
        
        # asbd_id
        asbd_patterns = [
            r'"async_get_token":"(\d+)"',
            r'x-asbd-id["\s:]+(\d+)',
            r'asbd_id=(\d+)',
        ]
        for pattern in asbd_patterns:
            match = re.search(pattern, html)
            if match:
                self.asbd_id = match.group(1)
                break
        
        # session state
        s_match = re.search(r'"s":"([^"]+)"', html)
        if s_match:
            self.session_state = s_match.group(1)
        
        # rev
        rev_patterns = [
            r'"client_revision":(\d+)',
            r'__spin_r=(\d+)',
            r'"server_revision":(\d+)',
        ]
        for pattern in rev_patterns:
            match = re.search(pattern, html)
            if match:
                self.rev = match.group(1)
                break
        
        spin_b_match = re.search(r'__spin_b=([^&"\s]+)', html)
        if spin_b_match:
            self.spin_b = spin_b_match.group(1)
        
        spin_t_match = re.search(r'__spin_t=(\d+)', html)
        if spin_t_match:
            self.spin_t = spin_t_match.group(1)
        else:
            self.spin_t = str(int(time.time()))
        
        return bool(self.lsd)
    
    def _extract_doc_ids_from_scripts(self, html: str) -> None:
        """从脚本中提取 doc_id"""
        patterns = [
            r'"params":\{"id":"(\d+)","metadata":\{[^}]*\},"name":"([^"]+)"\}',
            r'"name":"(SAM[^"]+)"[^}]*"id":"(\d+)"',
            r'"(useSAM[^"]+|SAM[^"]+)"[^}]*?"doc_id":\s*"(\d+)"',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, html)
            for match in matches:
                if len(match) == 2:
                    if match[0].isdigit():
                        doc_id, friendly_name = match
                    else:
                        friendly_name, doc_id = match
                    
                    if friendly_name.startswith(("SAM", "useSAM")):
                        self.doc_ids[friendly_name] = doc_id
    
    def _get_common_params(self) -> dict[str, str]:
        """获取公共请求参数"""
        self.req_counter += 1
        params = {
            "av": "0",
            "__user": "0",
            "__a": "1",
            "__req": hex(self.req_counter)[2:],
            "__hs": self.hs or "20421.HYP:ai_demos_pkg.2.1...0",
            "dpr": "1",
            "__rev": self.rev or "1030431060",
            "__spin_r": self.rev or "1030431060",
            "__spin_b": self.spin_b or "trunk",
            "__spin_t": self.spin_t or str(int(time.time())),
            "__ccg": "GOOD",
            "__comet_req": "62",
            "lsd": self.lsd,
            "jazoest": self.jazoest,
            "__jssesw": "1",
            "fb_api_caller_class": "RelayModern",
            "server_timestamps": "true",
            "__crn": "comet.aidemos.AIDemosSAM3EditorCometRoute",
        }
        
        if self.hsi:
            params["__hsi"] = self.hsi
        if self.session_state:
            params["__s"] = self.session_state
            
        return params
    
    def _get_common_headers(self) -> dict[str, str]:
        """获取公共请求头"""
        return {
            "Origin": self.BASE_URL,
            "x-asbd-id": self.asbd_id or "359341",
            "x-fb-lsd": self.lsd,
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
        }
    
    async def initialize(self) -> bool:
        """初始化会话"""
        logger.debug(f"SAM3 initializing, URL: {self.EDITOR_URL}")
        
        try:
            client = await self._get_client()
            response = await client.get(self.EDITOR_URL)
            response.raise_for_status()
            
            html = response.text
            logger.debug(f"SAM3 got HTML, length: {len(html)}")
            
            if not self._extract_tokens_from_html(html):
                logger.error("SAM3 failed to extract LSD token")
                return False
            
            self._extract_doc_ids_from_scripts(html)
            
            logger.debug(f"SAM3 initialized, lsd={self.lsd[:20] if self.lsd else None}...")
            return True
            
        except Exception as e:
            logger.exception(f"SAM3 initialize failed: {e}")
            return False
    
    async def upload_image(self, image_path: str) -> str | None:
        """上传图像"""
        logger.debug(f"SAM3 uploading image: {image_path}")
        
        image_path = Path(image_path)
        if not image_path.exists():
            logger.error(f"SAM3 image file not found: {image_path}")
            return None
        
        mime_type = self._get_mime_type(image_path)
        
        data = self._get_common_params()
        data.update({
            "fb_api_req_friendly_name": "useSAMUploadMediaMutation",
            "variables": json.dumps({
                "input": {
                    "client_mutation_id": "1",
                    "actor_id": "0",
                    "file": "file"
                }
            }),
            "doc_id": self._get_doc_id("useSAMUploadMediaMutation"),
        })
        
        headers = self._get_common_headers()
        
        try:
            client = await self._get_client()
            url = f"{self.GRAPHQL_URL}?lsd={self.lsd}&jazoest={self.jazoest}"
            
            with open(image_path, 'rb') as f:
                files = {"file": (image_path.name, f, mime_type)}
                response = await client.post(url, data=data, files=files, headers=headers)
            
            response.raise_for_status()
            result = response.json()
            
            if "data" in result and "upload_media" in result["data"]:
                self.media_id = result["data"]["upload_media"]["id"]
                logger.debug(f"SAM3 upload success, media_id: {self.media_id}")
                return self.media_id
            else:
                logger.error(f"SAM3 upload response error: {json.dumps(result)[:500]}")
                return None
                
        except Exception as e:
            logger.exception(f"SAM3 upload failed: {e}")
            return None
    
    async def query_media(self, media_id: str) -> dict | None:
        """查询媒体信息"""
        logger.debug(f"SAM3 querying media: {media_id}")
        
        data = self._get_common_params()
        data.update({
            "fb_api_req_friendly_name": "SAMFBIDMediaQuery",
            "variables": json.dumps({
                "id": media_id,
                "width": 1920,
                "height": 1920
            }),
            "doc_id": self._get_doc_id("SAMFBIDMediaQuery"),
        })
        
        headers = self._get_common_headers()
        headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "x-fb-friendly-name": "SAMFBIDMediaQuery",
            "Referer": f"{self.EDITOR_URL}/?media_id={media_id}",
        })
        
        try:
            client = await self._get_client()
            response = await client.post(self.GRAPHQL_URL, data=data, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            
            if "data" in result and "asset" in result["data"]:
                asset = result["data"]["asset"]
                if "file" in asset and "id" in asset["file"]:
                    self.file_id = asset["file"]["id"]
                logger.debug(f"SAM3 media query success, file_id: {self.file_id}")
                return asset
            else:
                logger.error("SAM3 media query error")
                return None
                
        except Exception as e:
            logger.exception(f"SAM3 media query failed: {e}")
            return None
    
    async def start_session(self, media_path: str) -> str | None:
        """启动分割会话"""
        logger.debug("SAM3 starting session...")
        
        data = self._get_common_params()
        data.update({
            "fb_api_req_friendly_name": "SAM3ModelStartSessionMutation",
            "variables": json.dumps({
                "input": {
                    "media_path": media_path,
                    "model_version": self.model_version,
                    "actor_id": "0",
                    "client_mutation_id": "1"
                }
            }),
            "doc_id": self._get_doc_id("SAM3ModelStartSessionMutation"),
        })
        
        headers = self._get_common_headers()
        headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "x-fb-friendly-name": "SAM3ModelStartSessionMutation",
            "x-fb-tenant-routing-control": "genai",
            "Referer": f"{self.BASE_URL}/static_resources/webworker/init_script/?worker_type=MODULE",
        })
        
        try:
            client = await self._get_client()
            response = await client.post(self.GRAPHQL_URL, data=data, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            
            if "data" in result and "start_session" in result["data"]:
                self.session_id = result["data"]["start_session"]["session_id"]
                logger.debug(f"SAM3 session started: {self.session_id[:30]}...")
                return self.session_id
            else:
                errors = result.get("errors", [])
                if errors:
                    logger.error(f"SAM3 API error: {errors}")
                return None
                
        except Exception as e:
            logger.exception(f"SAM3 start session failed: {e}")
            return None
    
    async def add_prompt(self, text: str, frame_index: int = 0) -> SegmentationResult | None:
        """添加分割提示"""
        if not self.session_id:
            logger.error("SAM3 session ID not set")
            return None
        
        logger.debug(f'SAM3 segmenting with prompt: "{text}"')
        
        data = self._get_common_params()
        data.update({
            "fb_api_req_friendly_name": "SAM3ModelAddPromptMutation",
            "variables": json.dumps({
                "input": {
                    "frame_index": frame_index,
                    "model_version": self.model_version,
                    "session_id": self.session_id,
                    "text": text,
                    "actor_id": "0",
                    "client_mutation_id": "3"
                }
            }),
            "doc_id": self._get_doc_id("SAM3ModelAddPromptMutation"),
        })
        
        headers = self._get_common_headers()
        headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "x-fb-friendly-name": "SAM3ModelAddPromptMutation",
            "x-fb-tenant-routing-control": "genai",
            "Referer": f"{self.EDITOR_URL}/?media_id={self.media_id}",
        })
        
        try:
            client = await self._get_client()
            response = await client.post(self.GRAPHQL_URL, data=data, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            
            if "data" in result:
                prompts_data = result["data"].get("add_prompts")
                if prompts_data:
                    segmentation = SegmentationResult(
                        frame_index=prompts_data.get("frame_index", 0),
                        mask_bboxes=prompts_data.get("mask_bboxes", []),
                        image_masks=prompts_data.get("image_masks", [])
                    )
                    logger.debug(f"SAM3 segmentation done, found {segmentation.object_count} objects")
                    return segmentation
                else:
                    errors = result.get("errors", [])
                    if errors:
                        logger.error(f"SAM3 API error: {errors}")
                    return None
            else:
                return None
                
        except Exception as e:
            logger.exception(f"SAM3 segmentation failed: {e}")
            return None
    
    async def segment_image(self, image_path: str, prompt: str) -> SegmentationResult | None:
        """完整的图像分割流程"""
        if not self.lsd:
            if not await self.initialize():
                logger.error("SAM3 initialize failed")
                return None
        
        media_id = await self.upload_image(image_path)
        if not media_id:
            logger.error("SAM3 upload failed")
            return None
        
        media_info = await self.query_media(media_id)
        if not media_info:
            logger.error("SAM3 query media failed")
            return None
        
        if not self.file_id:
            logger.error("SAM3 no file_id")
            return None
        
        session_id = await self.start_session(self.file_id)
        if not session_id:
            logger.error("SAM3 start session failed")
            return None
        
        result = await self.add_prompt(prompt)
        if not result:
            logger.error("SAM3 add prompt failed")
        return result
    
    async def close(self):
        """关闭客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None


class SAM3Provider(AIProvider):
    """SAM3 图像分割提供者"""
    
    def __init__(self):
        # 从项目配置获取设置
        self.verify_ssl = settings.sam3_verify_ssl
        self.proxy = settings.sam3_proxy
        self._client: SAM3Client | None = None
        self._temp_dir = tempfile.mkdtemp(prefix="captcha_solver_sam3_")
    
    @property
    def provider_type(self) -> AIProviderType:
        return AIProviderType.SAM3
    
    @property
    def is_available(self) -> bool:
        return settings.sam3_enabled and HAS_PIL
    
    async def _get_client(self) -> SAM3Client:
        """获取 SAM3 客户端"""
        if self._client is None:
            self._client = SAM3Client(
                verify_ssl=self.verify_ssl,
                proxy=self.proxy,
            )
        return self._client
    
    async def analyze_captcha(
        self,
        image_data: bytes,
        target_description: str,
        grid_size: tuple[int, int] = (3, 3),
    ) -> ImageAnalysisResult:
        """分析验证码图片"""
        if not HAS_PIL:
            return ImageAnalysisResult(
                success=False,
                target_cells=[],
                confidence=0.0,
                error="PIL/numpy not available",
            )
        
        try:
            # 保存图像到临时文件
            temp_path = Path(self._temp_dir) / f"captcha_{int(time.time() * 1000)}.png"
            temp_path.write_bytes(image_data)
            
            try:
                # 执行分割
                client = await self._get_client()
                result = await client.segment_image(str(temp_path), target_description)
                
                if result is None:
                    return ImageAnalysisResult(
                        success=False,
                        target_cells=[],
                        confidence=0.0,
                        error="SAM3 segmentation failed",
                    )
                
                # 分析 mask 确定目标格子
                target_cells = await self._analyze_mask(
                    result, image_data, grid_size
                )
                
                # 根据检测到的对象数量计算置信度
                confidence = 0.95 if result.object_count > 0 else 0.5
                
                return ImageAnalysisResult(
                    success=True,
                    target_cells=target_cells,
                    confidence=confidence,
                )
                
            finally:
                # 清理临时文件
                if temp_path.exists():
                    temp_path.unlink()
                    
        except Exception as e:
            logger.exception(f"SAM3 analysis failed: {e}")
            return ImageAnalysisResult(
                success=False,
                target_cells=[],
                confidence=0.0,
                error=str(e),
            )
    
    async def _analyze_mask(
        self,
        result: SegmentationResult,
        image_data: bytes,
        grid_size: tuple[int, int],
    ) -> list[tuple[int, int]]:
        """分析 mask 确定目标所在的格子"""
        mask_arr = result.get_mask_array()
        if mask_arr is None:
            logger.warning("SAM3: mask_arr is None")
            return []
        
        # 获取原图尺寸
        img = Image.open(io.BytesIO(image_data))
        width, height = img.size
        rows, cols = grid_size
        
        cell_width = width // cols
        cell_height = height // rows
        
        # 获取 mask 尺寸
        mask_h, mask_w = mask_arr.shape
        scale_x = mask_w / width
        scale_y = mask_h / height
        
        # Debug info
        logger.debug(f"SAM3 mask analysis: img={width}x{height}, mask={mask_w}x{mask_h}, grid={rows}x{cols}")
        logger.debug(f"SAM3 mask: non-zero pixels = {np.sum(mask_arr > 0)}, total = {mask_arr.size}")
        
        target_cells = []
        
        # 检查每个格子
        for row in range(rows):
            for col in range(cols):
                # 计算格子在 mask 坐标中的区域
                x1 = int(col * cell_width * scale_x)
                y1 = int(row * cell_height * scale_y)
                x2 = int((col + 1) * cell_width * scale_x)
                y2 = int((row + 1) * cell_height * scale_y)
                
                # 确保有效边界
                x2 = min(x2, mask_w)
                y2 = min(y2, mask_h)
                
                # 检查格子是否包含目标
                cell_mask = mask_arr[y1:y2, x1:x2]
                if cell_mask.size > 0 and np.any(cell_mask > 0):
                    # 计算覆盖率
                    coverage = np.sum(cell_mask > 0) / cell_mask.size
                    logger.debug(f"  Cell ({row},{col}): coverage={coverage:.3f}")
                    # 如果覆盖率超过阈值，认为包含目标
                    if coverage > 0.05:  # 5% 阈值
                        target_cells.append((row, col))
        
        logger.debug(f"SAM3 target cells: {target_cells}")
        return target_cells
    
    async def close(self):
        """关闭提供者"""
        if self._client:
            await self._client.close()
            self._client = None
        
        # 清理临时目录
        import shutil
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
