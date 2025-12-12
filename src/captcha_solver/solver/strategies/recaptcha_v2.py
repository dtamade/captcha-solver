"""reCAPTCHA v2 求解策略"""

import asyncio

from loguru import logger
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from ...ai import get_ai_manager
from ..base import CaptchaSolver, CaptchaType, SolveResult


class RecaptchaV2Solver(CaptchaSolver):
    """reCAPTCHA v2 求解器"""

    @property
    def captcha_type(self) -> CaptchaType:
        return CaptchaType.RECAPTCHA_V2

    @property
    def max_retries(self) -> int:
        return 3

    async def detect(self, page: Page) -> bool:
        """检测页面是否包含 reCAPTCHA v2"""
        try:
            # 检查 reCAPTCHA iframe
            iframe = await page.query_selector('iframe[src*="recaptcha"]')
            return iframe is not None
        except Exception:
            return False

    async def solve(
        self,
        page: Page,
        website_url: str,
        website_key: str,
    ) -> SolveResult:
        """求解 reCAPTCHA v2"""
        retry_count = 0
        
        while retry_count < self.max_retries:
            try:
                result = await self._attempt_solve(page)
                
                if result.success:
                    result.retry_count = retry_count
                    return result
                
                retry_count += 1
                logger.warning(f"Solve attempt {retry_count} failed, retrying...")
                
                # 刷新页面重试
                await page.reload(wait_until="networkidle")
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.exception(f"Solve attempt error: {e}")
                retry_count += 1
        
        return SolveResult(
            success=False,
            error_code="CAPTCHA_UNSOLVABLE",
            error_desc="Max retries exceeded",
            retry_count=retry_count,
        )

    async def _attempt_solve(self, page: Page) -> SolveResult:
        """单次求解尝试"""
        try:
            # 1. 找到并点击 reCAPTCHA checkbox
            logger.debug("Looking for reCAPTCHA checkbox...")
            
            # 等待 reCAPTCHA iframe 加载
            checkbox_frame = await self._get_checkbox_frame(page)
            if not checkbox_frame:
                return SolveResult(
                    success=False,
                    error_code="NO_CHECKBOX",
                    error_desc="Cannot find reCAPTCHA checkbox",
                )
            
            # 点击 checkbox
            checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
            if checkbox:
                await checkbox.click()
                await asyncio.sleep(2)
            
            # 2. 检查是否直接通过 (无需挑战)
            token = await self.get_token(page)
            if token:
                logger.info("reCAPTCHA passed without challenge")
                return SolveResult(success=True, token=token)
            
            # 3. 处理图像挑战
            logger.debug("Handling image challenge...")
            challenge_result = await self._solve_image_challenge(page)
            
            if not challenge_result.success:
                return challenge_result
            
            # 4. 获取最终 token
            await asyncio.sleep(1)
            token = await self.get_token(page)
            
            if token:
                return SolveResult(success=True, token=token)
            
            return SolveResult(
                success=False,
                error_code="NO_TOKEN",
                error_desc="Failed to get token after challenge",
            )
            
        except PlaywrightTimeout:
            return SolveResult(
                success=False,
                error_code="TIMEOUT",
                error_desc="Operation timed out",
            )

    async def _get_checkbox_frame(self, page: Page):
        """获取 checkbox iframe"""
        try:
            # 等待 iframe 出现
            await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
            
            # 获取所有 frames
            for frame in page.frames:
                if "recaptcha/api2/anchor" in frame.url:
                    return frame
            
            return None
        except Exception:
            return None

    async def _get_challenge_frame(self, page: Page):
        """获取挑战 iframe"""
        try:
            await page.wait_for_selector('iframe[src*="recaptcha/api2/bframe"]', timeout=10000)
            
            for frame in page.frames:
                if "recaptcha/api2/bframe" in frame.url:
                    return frame
            
            return None
        except Exception:
            return None

    async def _solve_image_challenge(self, page: Page) -> SolveResult:
        """解决图像选择挑战"""
        try:
            # 获取挑战 frame
            challenge_frame = await self._get_challenge_frame(page)
            if not challenge_frame:
                return SolveResult(
                    success=False,
                    error_code="NO_CHALLENGE_FRAME",
                    error_desc="Cannot find challenge frame",
                )
            
            # 最多尝试 5 轮挑战
            for round_num in range(5):
                logger.debug(f"Challenge round {round_num + 1}")
                
                # 获取挑战描述
                prompt_element = await challenge_frame.query_selector(".rc-imageselect-desc-wrapper")
                if not prompt_element:
                    prompt_element = await challenge_frame.query_selector(".rc-imageselect-instructions")
                
                prompt_text = ""
                if prompt_element:
                    prompt_text = await prompt_element.inner_text()
                    logger.debug(f"Challenge prompt: {prompt_text}")
                
                # 提取目标描述 (如 "traffic lights")
                target = self._extract_target(prompt_text)
                
                # 截取挑战图片
                image_element = await challenge_frame.query_selector(".rc-imageselect-challenge")
                if not image_element:
                    image_element = await challenge_frame.query_selector(".rc-image-tile-wrapper")
                
                if not image_element:
                    return SolveResult(
                        success=False,
                        error_code="NO_IMAGE",
                        error_desc="Cannot find challenge image",
                    )
                
                # 截取图片
                image_data = await image_element.screenshot()
                
                # 确定网格大小
                grid_size = await self._detect_grid_size(challenge_frame)
                
                # 调用 AI 分析
                ai_manager = await get_ai_manager()
                analysis = await ai_manager.analyze_captcha(
                    image_data=image_data,
                    target_description=target,
                    grid_size=grid_size,
                )
                
                if not analysis.success:
                    logger.warning(f"AI analysis failed: {analysis.error}")
                    # 继续尝试
                    continue
                
                # 点击目标格子
                await self._click_cells(challenge_frame, analysis.target_cells, grid_size)
                
                # 点击验证按钮
                await asyncio.sleep(0.5)
                verify_button = await challenge_frame.query_selector("#recaptcha-verify-button")
                if verify_button:
                    await verify_button.click()
                
                await asyncio.sleep(2)
                
                # 检查是否完成
                token = await self.get_token(page)
                if token:
                    return SolveResult(success=True, token=token)
                
                # 检查是否有新挑战 (继续循环)
                new_challenge = await challenge_frame.query_selector(".rc-imageselect-challenge")
                if not new_challenge:
                    break
            
            return SolveResult(
                success=False,
                error_code="CHALLENGE_FAILED",
                error_desc="Failed to complete image challenge",
            )
            
        except Exception as e:
            logger.exception(f"Image challenge error: {e}")
            return SolveResult(
                success=False,
                error_code="CHALLENGE_ERROR",
                error_desc=str(e),
            )

    def _extract_target(self, prompt: str) -> str:
        """从提示文本提取目标描述"""
        # 示例: "Select all images with traffic lights"
        prompt_lower = prompt.lower()
        
        # 常见目标关键词
        targets = [
            "traffic light", "traffic lights",
            "crosswalk", "crosswalks",
            "bicycle", "bicycles",
            "bus", "buses",
            "car", "cars",
            "fire hydrant", "fire hydrants",
            "motorcycle", "motorcycles",
            "parking meter", "parking meters",
            "stairs", "staircase",
            "bridge", "bridges",
            "chimney", "chimneys",
            "boat", "boats",
            "palm tree", "palm trees",
            "mountain", "mountains",
            "taxi", "taxis",
        ]
        
        for target in targets:
            if target in prompt_lower:
                return target
        
        # 默认返回原始文本的一部分
        if "with" in prompt_lower:
            return prompt.split("with")[-1].strip()
        
        return "object"

    async def _detect_grid_size(self, frame) -> tuple[int, int]:
        """检测网格大小"""
        try:
            # 检查是否是 4x4 网格
            tiles = await frame.query_selector_all(".rc-image-tile-44")
            if tiles and len(tiles) > 0:
                return (4, 4)
            
            # 默认 3x3
            return (3, 3)
        except Exception:
            return (3, 3)

    async def _click_cells(
        self,
        frame,
        target_cells: list[tuple[int, int]],
        grid_size: tuple[int, int],
    ) -> None:
        """点击目标格子"""
        rows, cols = grid_size
        
        for row, col in target_cells:
            if row < 0 or row >= rows or col < 0 or col >= cols:
                continue
            
            # 计算格子索引 (从 0 开始)
            index = row * cols + col
            
            try:
                # 尝试点击对应的 tile
                selector = f".rc-imageselect-tile:nth-child({index + 1})"
                tile = await frame.query_selector(selector)
                
                if not tile:
                    # 备选选择器
                    tiles = await frame.query_selector_all(".rc-imageselect-tile")
                    if index < len(tiles):
                        tile = tiles[index]
                
                if tile:
                    await tile.click()
                    await asyncio.sleep(0.3)  # 点击间隔
                    
            except Exception as e:
                logger.warning(f"Failed to click cell ({row}, {col}): {e}")
