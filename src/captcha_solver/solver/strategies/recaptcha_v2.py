"""reCAPTCHA v2 求解策略（图像 + 音频合并版，默认音频）

支持两种模式：
1. URL 模式：访问用户提供的网站 URL，在页面上求解 reCAPTCHA
2. Sitekey 模式：仅使用 sitekey 和域名，通过注入 HTML 的方式求解
"""

import asyncio
import base64
from typing import Literal, Optional, Callable, Awaitable

from loguru import logger
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from ...ai import get_ai_manager
from ...ai.base import AIProviderType
from ..base import CaptchaSolver, CaptchaType, SolveResult

TranscribeFn = Callable[[bytes, str], Awaitable[str]]


def _build_recaptcha_html(sitekey: str, is_enterprise: bool = False) -> str:
    """构建包含 reCAPTCHA 的最小 HTML 页面"""
    if is_enterprise:
        script_url = "https://www.recaptcha.net/recaptcha/enterprise.js"
    else:
        script_url = "https://www.google.com/recaptcha/api.js"
    
    return f'''<!DOCTYPE html>
<html>
<head>
    <title>reCAPTCHA</title>
    <script src="{script_url}" async defer></script>
</head>
<body>
    <form id="captcha-form">
        <div class="g-recaptcha" data-sitekey="{sitekey}"></div>
    </form>
</body>
</html>'''


class RecaptchaV2Solver(CaptchaSolver):
    """
    reCAPTCHA v2 求解器
    
    支持两种求解模式：
    1. URL 模式：传入 website_url，访问实际网站求解
    2. Sitekey 模式：传入 website_key + website_domain，通过注入 HTML 求解
    """

    def __init__(
        self,
        mode: Literal["image", "audio"] = "audio",
        preferred_ai_provider: Optional[AIProviderType] = None,
        transcribe: Optional[TranscribeFn] = None,
        language: str = "en",
    ) -> None:
        self._mode = mode
        self._preferred_ai_provider = preferred_ai_provider
        self._transcribe = transcribe
        self._language = language

    @property
    def captcha_type(self) -> CaptchaType:
        return CaptchaType.RECAPTCHA_V2

    @property
    def max_retries(self) -> int:
        return 5  # Increased for rate limit scenarios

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
        website_url: Optional[str] = None,
        website_key: Optional[str] = None,
        website_domain: Optional[str] = None,
        is_enterprise: bool = False,
        preferred_ai_provider: AIProviderType | None = None,
    ) -> SolveResult:
        """
        求解 reCAPTCHA v2
        
        支持两种模式：
        1. URL 模式：传入 website_url，访问实际网站求解
        2. Sitekey 模式：传入 website_key + website_domain，通过注入 HTML 求解
        
        Args:
            page: Playwright 页面对象
            website_url: 网站 URL（URL 模式）
            website_key: reCAPTCHA sitekey
            website_domain: 网站域名（Sitekey 模式必填，如 https://example.com）
            is_enterprise: 是否为 reCAPTCHA Enterprise 版本
            preferred_ai_provider: 首选 AI 提供商
        """
        # 允许在调用时覆盖 provider
        if preferred_ai_provider is not None:
            self._preferred_ai_provider = preferred_ai_provider
        
        # 确定求解模式
        use_sitekey_mode = False
        if website_domain and website_key:
            # Sitekey 模式：通过注入 HTML 求解
            use_sitekey_mode = True
            logger.info(f"Using sitekey mode: domain={website_domain}, key={website_key[:20]}..., enterprise={is_enterprise}")
        elif website_url:
            # URL 模式：访问实际网站
            logger.info(f"Using URL mode: {website_url}")
        else:
            return SolveResult(
                success=False,
                error_code="INVALID_PARAMS",
                error_desc="Must provide either website_url or (website_key + website_domain)"
            )

        retry_count = 0
        while retry_count < self.max_retries:
            try:
                if use_sitekey_mode:
                    # Sitekey 模式：先导航到域名建立 origin，然后注入 HTML
                    result = await self._solve_with_sitekey(
                        page, website_key, website_domain, is_enterprise
                    )
                else:
                    # URL 模式：直接在页面上求解
                    result = await self._attempt_solve(page)
                
                if result.success:
                    result.retry_count = retry_count
                    return result

                retry_count += 1
                logger.warning(f"Solve attempt {retry_count} failed, retrying…")
                
                if use_sitekey_mode:
                    # Sitekey 模式：重新导航并注入
                    pass  # 下一轮循环会重新执行 _solve_with_sitekey
                else:
                    # URL 模式：刷新页面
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
    
    async def _solve_with_sitekey(
        self,
        page: Page,
        sitekey: str,
        domain: str,
        is_enterprise: bool = False,
    ) -> SolveResult:
        """
        通过 sitekey 求解 reCAPTCHA
        
        原理：使用 page.route() 在导航过程中直接注入包含 reCAPTCHA 的 HTML
        这样可以在一次导航中完成，效率更高
        """
        try:
            html = _build_recaptcha_html(sitekey, is_enterprise)
            
            # 使用 route 拦截主文档请求，返回我们的 HTML
            async def handle_route(route):
                req = route.request
                # 只拦截主文档请求（导航请求）
                if req.resource_type == "document" and "/_captcha" in req.url:
                    await route.fulfill(
                        status=200,
                        content_type="text/html; charset=utf-8",
                        body=html,
                    )
                else:
                    # 其他请求正常放行（包括 reCAPTCHA 脚本和 iframe）
                    await route.continue_()
            
            # 设置路由拦截
            await page.route("**/*", handle_route)
            
            # 导航到域名下的一个特殊路径（会被拦截并返回我们的 HTML）
            captcha_url = f"{domain.rstrip('/')}/_captcha"
            logger.info(f"[Sitekey] Navigating to {captcha_url} (with route injection)")
            
            try:
                await page.goto(captcha_url, wait_until="networkidle", timeout=30000)
            except Exception as e:
                # networkidle 可能超时，但页面可能已经加载
                logger.debug(f"[Sitekey] Navigation warning (may be normal): {e}")
            
            # 移除路由拦截（避免影响后续操作）
            await page.unroute("**/*", handle_route)
            
            # 等待 reCAPTCHA 加载
            await asyncio.sleep(2)
            
            # 检查 reCAPTCHA 是否出现
            checkbox_frame = await self._get_checkbox_frame(page)
            if not checkbox_frame:
                logger.error("[Sitekey] reCAPTCHA checkbox not found after injection")
                return SolveResult(
                    success=False,
                    error_code="RECAPTCHA_LOAD_FAILED",
                    error_desc="Failed to load reCAPTCHA after HTML injection"
                )
            
            logger.info("[Sitekey] reCAPTCHA loaded, starting solve...")
            
            # 正常求解流程
            return await self._attempt_solve(page)
            
        except Exception as e:
            logger.exception(f"[Sitekey] Error: {e}")
            return SolveResult(
                success=False,
                error_code="SITEKEY_SOLVE_ERROR",
                error_desc=str(e)
            )

    async def _attempt_solve(self, page: Page) -> SolveResult:
        """单次求解尝试（按 mode 顺序尝试图像/音频）"""
        try:
            # 1. 点击 checkbox
            logger.debug("Looking for reCAPTCHA checkbox…")
            checkbox_frame = await self._get_checkbox_frame(page)
            if not checkbox_frame:
                return SolveResult(success=False, error_code="NO_CHECKBOX", error_desc="Cannot find reCAPTCHA checkbox")

            checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
            if checkbox:
                await checkbox.click()
                # 等待挑战出现或直接通过
                try:
                    await page.wait_for_selector('iframe[src*="recaptcha"][src*="bframe"]', timeout=3000)
                except Exception:
                    await asyncio.sleep(0.5)

            # 2. 已直接通过？
            token = await self.get_token(page)
            if token:
                logger.info("reCAPTCHA passed without challenge")
                return SolveResult(success=True, token=token)

            # 3. 按配置的模式求解（默认音频）
            if self._mode == "image":
                logger.debug("Handling image challenge…")
                res = await self._solve_image_challenge(page)
            else:
                logger.debug("Handling audio challenge…")
                res = await self._solve_audio_challenge(page)

            # 4. 检查 token
            await asyncio.sleep(1)
            token = await self.get_token(page)
            if token:
                return SolveResult(success=True, token=token)

            return res or SolveResult(success=False, error_code="NO_TOKEN", error_desc="Failed to get token after challenge")

        except PlaywrightTimeout:
            return SolveResult(success=False, error_code="TIMEOUT", error_desc="Operation timed out")

    async def _get_checkbox_frame(self, page: Page):
        """获取 checkbox iframe（支持标准版和 Enterprise 版）"""
        try:
            # 等待 iframe 出现 - 支持多种格式
            # 标准版: google.com/recaptcha/api2/anchor
            # Enterprise: recaptcha.net/recaptcha/enterprise/anchor
            await page.wait_for_selector(
                'iframe[src*="recaptcha"][src*="anchor"]',
                timeout=10000
            )
            
            # 获取所有 frames
            for frame in page.frames:
                if "recaptcha" in frame.url and "anchor" in frame.url:
                    return frame
            
            return None
        except Exception as e:
            logger.debug(f"Failed to get checkbox frame: {e}")
            return None

    async def _get_challenge_frame(self, page: Page):
        """获取挑战 iframe（支持标准版和 Enterprise 版）"""
        try:
            # 支持多种格式
            # 标准版: google.com/recaptcha/api2/bframe
            # Enterprise: recaptcha.net/recaptcha/enterprise/bframe
            await page.wait_for_selector(
                'iframe[src*="recaptcha"][src*="bframe"]',
                timeout=10000
            )
            
            for frame in page.frames:
                if "recaptcha" in frame.url and "bframe" in frame.url:
                    return frame
            
            return None
        except Exception as e:
            logger.debug(f"Failed to get challenge frame: {e}")
            return None

    async def _solve_image_challenge(self, page: Page) -> SolveResult:
        """解决图像选择挑战"""
        try:
            challenge_frame = await self._get_challenge_frame(page)
            if not challenge_frame:
                return SolveResult(
                    success=False,
                    error_code="NO_CHALLENGE_FRAME",
                    error_desc="Cannot find challenge frame",
                )
            
            # 最多尝试 10 轮挑战
            for round_num in range(10):
                logger.debug(f"Challenge round {round_num + 1}")
                
                # 提取目标关键词 (直接从 <strong> 元素获取)
                target = await self._extract_target(challenge_frame)
                logger.debug(f"Challenge target: {target}")
                
                # 检测是否是动态挑战
                is_dynamic = await self._is_dynamic_challenge(challenge_frame)
                grid_size = await self._detect_grid_size(challenge_frame)
                
                if is_dynamic:
                    await self._solve_dynamic_challenge(challenge_frame, target, grid_size)
                else:
                    await self._solve_static_challenge(challenge_frame, target, grid_size)
                
                # 点击验证/跳过按钮
                await asyncio.sleep(0.5)
                verify_button = await challenge_frame.query_selector("#recaptcha-verify-button")
                if verify_button:
                    await verify_button.click()
                
                await asyncio.sleep(2)
                
                # 检查是否完成
                token = await self.get_token(page)
                if token:
                    return SolveResult(success=True, token=token)
                
                # 检查是否有新挑战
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
            return SolveResult(success=False, error_code="CHALLENGE_ERROR", error_desc=str(e))

    async def _extract_target(self, frame) -> str:
        """从 <strong> 元素直接获取目标关键词"""
        try:
            strong = await frame.query_selector(".rc-imageselect-desc-wrapper strong")
            if strong:
                target = await strong.inner_text()
                if target:
                    return target.strip()
            return "object"
        except Exception:
            return "object"

    async def _is_dynamic_challenge(self, frame) -> bool:
        """
        检测是否是动态挑战 (点击后格子会刷新)
        
        动态挑战提示: "Click verify once there are none left" / "在没有新图片可以点按后"
        静态挑战提示: "If there are none, click skip" / "如果没有，请点击跳过"
        """
        try:
            instructions = await frame.query_selector(".rc-imageselect-instructions")
            if instructions:
                text = (await instructions.inner_text()).lower()
                # 动态挑战标识 (English)
                dynamic_markers = ["once there are none left", "none left", "new images"]
                return any(m in text for m in dynamic_markers)
            return False
        except Exception:
            return False

    async def _solve_static_challenge(self, frame, target: str, grid_size: tuple[int, int]) -> None:
        """静态挑战: 一次性点击所有目标"""
        image_element = await frame.query_selector("#rc-imageselect-target")
        if not image_element:
            image_element = await frame.query_selector(".rc-imageselect-challenge")
        if not image_element:
            return
        
        image_data = await image_element.screenshot()
        
        ai_manager = await get_ai_manager()
        analysis = await ai_manager.analyze_captcha(
            image_data=image_data,
            target_description=target,
            grid_size=grid_size,
            preferred_provider=getattr(self, '_preferred_ai_provider', None),
        )
        
        if analysis.success and analysis.target_cells:
            logger.debug(f"Static: clicking {len(analysis.target_cells)} cells")
            await self._click_cells(frame, analysis.target_cells, grid_size)

    async def _solve_dynamic_challenge(
        self, frame, target: str, grid_size: tuple[int, int], max_iterations: int = 10
    ) -> None:
        """动态挑战: 一次性点击所有识别到的格子，等待刷新后再识别"""
        rows, cols = grid_size
        
        for iteration in range(max_iterations):
            image_element = await frame.query_selector("#rc-imageselect-target")
            if not image_element:
                image_element = await frame.query_selector(".rc-imageselect-challenge")
            if not image_element:
                break
            
            image_data = await image_element.screenshot()
            
            ai_manager = await get_ai_manager()
            analysis = await ai_manager.analyze_captcha(
                image_data=image_data,
                target_description=target,
                grid_size=grid_size,
                preferred_provider=getattr(self, '_preferred_ai_provider', None),
            )
            
            if not analysis.success or not analysis.target_cells:
                logger.debug("Dynamic: no more targets")
                break
            
            logger.debug(f"Dynamic iteration {iteration + 1}: clicking {len(analysis.target_cells)} cells")
            
            # 一次性点击所有目标格子
            await self._click_cells(frame, analysis.target_cells, grid_size)
            
            # 等待动态刷新完成
            await asyncio.sleep(2.0)

    async def _detect_grid_size(self, frame) -> tuple[int, int]:
        """
        检测网格大小
        
        通过 table 的 class 判断:
        - .rc-imageselect-table-33 -> 3x3
        - .rc-imageselect-table-44 -> 4x4
        """
        try:
            # 检查是否是 4x4 网格 (优先检查 table class)
            table_44 = await frame.query_selector(".rc-imageselect-table-44")
            if table_44:
                return (4, 4)
            
            # 检查 3x3 网格
            table_33 = await frame.query_selector(".rc-imageselect-table-33")
            if table_33:
                return (3, 3)
            
            # 备选: 通过 tile class 判断
            tiles_44 = await frame.query_selector_all(".rc-image-tile-44")
            if tiles_44 and len(tiles_44) > 0:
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
        """点击目标格子 - 快速连续点击所有目标"""
        rows, cols = grid_size
        
        for row, col in target_cells:
            if row < 0 or row >= rows or col < 0 or col >= cols:
                continue
            
            index = row * cols + col
            
            try:
                # 每次重新查询 tiles（动态挑战中 DOM 可能已刷新）
                tiles = await frame.query_selector_all(".rc-imageselect-tile")
                if index < len(tiles):
                    await tiles[index].click()
                    await asyncio.sleep(0.1)
            except Exception as e:
                logger.warning(f"Failed to click cell ({row}, {col}): {e}")

    async def _solve_audio_challenge(self, page: Page) -> SolveResult:
        """处理音频挑战：切换音频、下载、ASR、提交与重试"""
        logger.info("[Audio] Starting audio challenge solver")
        try:
            frame = await self._get_challenge_frame(page)
            if not frame:
                logger.error("[Audio] Cannot find challenge frame")
                return SolveResult(success=False, error_code="NO_CHALLENGE_FRAME", error_desc="Cannot find challenge frame")

            # 如果没有语音转写函数，直接失败
            if not self._transcribe:
                logger.error("[Audio] No transcribe function provided")
                return SolveResult(success=False, error_code="NO_TRANSCRIBE_FN", error_desc="No speech-to-text function provided")

            # 点击音频按钮
            logger.info("[Audio] Looking for audio button...")
            audio_btn = await frame.query_selector("#recaptcha-audio-button")
            if not audio_btn:
                audio_btn = await frame.query_selector("button[aria-label*='audio']")
            if not audio_btn:
                logger.error("[Audio] Audio button not found")
                return SolveResult(success=False, error_code="NO_AUDIO_BUTTON", error_desc="Audio button not found")
            await audio_btn.click()
            logger.info("[Audio] Clicked audio button, waiting for audio challenge...")
            # 等待音频元素出现
            try:
                await frame.wait_for_selector("#audio-source, .rc-audiochallenge-play-button, .rc-doscaptcha-header", timeout=5000)
            except Exception:
                await asyncio.sleep(1)

            # 检测 "Try again later" 反自动化页面
            # 如果被 rate limit，直接返回失败，让上层重试循环重新构建页面
            if await self._check_rate_limited(frame):
                logger.warning("[Audio] Rate limited detected, will retry with fresh page...")
                return SolveResult(
                    success=False,
                    error_code="RATE_LIMITED",
                    error_desc="Google rate limit - retrying with fresh page"
                )

            # 最多尝试 8 段
            for attempt in range(8):
                logger.info(f"[Audio] === Attempt {attempt + 1}/8 ===")
                
                audio_src = await self._get_audio_src(frame)
                if not audio_src:
                    # 先检查是否是 rate limit
                    if await self._check_rate_limited(frame):
                        logger.error("[Audio] Rate limited - no audio available")
                        return SolveResult(
                            success=False,
                            error_code="RATE_LIMITED",
                            error_desc="Google rate limit - try different IP or use image mode"
                        )
                    
                    logger.warning("[Audio] No audio source found, reloading...")
                    reload_btn = await frame.query_selector("#recaptcha-reload-button")
                    if reload_btn:
                        try:
                            # 设置较短超时避免等太久
                            await reload_btn.click(timeout=5000)
                        except Exception as e:
                            logger.warning(f"[Audio] Reload click failed (may be rate limited): {e}")
                            # reload 按钮无法点击可能是 rate limit
                            if await self._check_rate_limited(frame):
                                return SolveResult(
                                    success=False,
                                    error_code="RATE_LIMITED",
                                    error_desc="Google rate limit - try different IP or use image mode"
                                )
                        await asyncio.sleep(1.5)
                    continue
                logger.info(f"[Audio] Audio source: {audio_src[:80]}...")

                audio_bytes = await self._download_via_frame(frame, audio_src)
                if not audio_bytes:
                    logger.warning("[Audio] Failed to download audio, reloading...")
                    reload_btn = await frame.query_selector("#recaptcha-reload-button")
                    if reload_btn:
                        try:
                            await reload_btn.click()
                        except Exception as e:
                            logger.warning(f"[Audio] Reload click failed: {e}")
                        await asyncio.sleep(1.5)
                    continue
                logger.info(f"[Audio] Downloaded {len(audio_bytes)} bytes")

                try:
                    logger.info("[Audio] Starting ASR transcription...")
                    text = await self._transcribe(audio_bytes, self._language)
                    logger.info(f"[Audio] ASR result: '{text}'")
                except Exception as e:
                    logger.warning(f"[Audio] ASR failed: {e}")
                    reload_btn = await frame.query_selector("#recaptcha-reload-button")
                    if reload_btn:
                        try:
                            await reload_btn.click()
                        except Exception as e2:
                            logger.warning(f"[Audio] Reload click failed: {e2}")
                        await asyncio.sleep(1.5)
                    continue

                if not text or not text.strip():
                    logger.warning("[Audio] ASR returned empty text, reloading...")
                    reload_btn = await frame.query_selector("#recaptcha-reload-button")
                    if reload_btn:
                        try:
                            await reload_btn.click()
                        except Exception as e:
                            logger.warning(f"[Audio] Reload click failed: {e}")
                        await asyncio.sleep(1.5)
                    continue

                # 填写答案
                answer = await frame.query_selector("#audio-response")
                if not answer:
                    answer = await frame.query_selector("input[type='text']")
                if not answer:
                    logger.error("[Audio] Audio input element not found")
                    return SolveResult(success=False, error_code="NO_AUDIO_INPUT", error_desc="Audio input not found")

                answer_text = text.strip()
                logger.info(f"[Audio] Filling answer: '{answer_text}'")
                await answer.fill(answer_text)
                
                verify_btn = await frame.query_selector("#recaptcha-verify-button")
                if verify_btn:
                    logger.info("[Audio] Clicking verify button...")
                await verify_btn.click()
                # 等待验证结果
                await asyncio.sleep(1.5)

                # 检查是否成功（通过检查token）
                token = await self._extract_token(page)
                if token:
                    logger.info(f"[Audio] SUCCESS! Got token: {token}")
                    return SolveResult(success=True, token=token)
                
                # 检查错误消息
                error_msg = await frame.query_selector(".rc-audiochallenge-error-message")
                if error_msg:
                    error_text = await error_msg.inner_text()
                    logger.warning(f"[Audio] Challenge error message: {error_text}")
                
                # 若未通过则尝试下一段
                logger.info("[Audio] Answer not accepted, trying next audio...")
                reload_btn = await frame.query_selector("#recaptcha-reload-button")
                if reload_btn:
                    try:
                        await reload_btn.click()
                    except Exception as e:
                        logger.warning(f"[Audio] Reload click failed: {e}")
                await asyncio.sleep(1.5)

            logger.error("[Audio] Max attempts reached, audio challenge failed")
            return SolveResult(success=False, error_code="AUDIO_FAILED", error_desc="Failed to complete audio challenge")
        except Exception as e:
            logger.exception(f"[Audio] Audio challenge error: {e}")
            return SolveResult(success=False, error_code="AUDIO_ERROR", error_desc=str(e))

    async def _extract_token(self, page: Page) -> Optional[str]:
        """从页面提取 reCAPTCHA token"""
        try:
            token_el = await page.query_selector("#g-recaptcha-response, textarea[name='g-recaptcha-response']")
            if token_el:
                token = await token_el.input_value()
                if token and len(token) > 20:
                    return token
            return None
        except Exception:
            return None

    async def _check_rate_limited(self, frame) -> bool:
        """检测是否触发了 Google 的 rate limit (Try again later)"""
        try:
            # 检查常见的 rate limit 元素
            selectors = [
                ".rc-doscaptcha-header-text",
                ".rc-doscaptcha-body-text", 
                ".rc-audiochallenge-error-message",
            ]
            for sel in selectors:
                el = await frame.query_selector(sel)
                if el:
                    text = (await el.inner_text()).lower()
                    if "try again later" in text or "automated queries" in text:
                        logger.warning(f"[RateLimit] Detected: {text[:100]}")
                        return True
            return False
        except Exception:
            return False


    async def _get_audio_src(self, frame) -> Optional[str]:
        audio_el = await frame.query_selector("#audio-source")
        if audio_el:
            src = await audio_el.get_attribute("src")
            if src:
                return src
        link = await frame.query_selector("a.rc-audiochallenge-tdownload-link, a.rc-audiochallenge-download-link")
        if link:
            href = await link.get_attribute("href")
            if href:
                return href
        return None

    async def _download_via_frame(self, frame, url: str) -> Optional[bytes]:
        try:
            b64: str | None = await frame.evaluate(
                "async (u) => {\n"
                "  const r = await fetch(u, {credentials: 'include'});\n"
                "  if (!r.ok) return null;\n"
                "  const ab = await r.arrayBuffer();\n"
                "  const bytes = new Uint8Array(ab);\n"
                "  let bin = '';\n"
                "  for (let i=0;i<bytes.length;i++){bin += String.fromCharCode(bytes[i]);}\n"
                "  return btoa(bin);\n"
                "}",
                url,
            )
            if not b64:
                return None
            return base64.b64decode(b64)
        except Exception as e:
            logger.warning(f"frame fetch error: {e}")
            return None
