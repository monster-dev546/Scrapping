from __future__ import annotations

import random
import time
from typing import Iterable

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright


class HumanBrowser:
    def __init__(
        self,
        *,
        headless: bool = True,
        slow_mo: int = 0,
        timeout_ms: int = 45000,
        seed: int | None = None,
        profile_dir: str | None = None,
    ) -> None:
        self.headless = headless
        self.slow_mo = slow_mo
        self.timeout_ms = timeout_ms
        self.profile_dir = profile_dir
        self.random = random.Random(seed)
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    def __enter__(self) -> "HumanBrowser":
        self._playwright = sync_playwright().start()
        if self.profile_dir:
            self._context = self._playwright.chromium.launch_persistent_context(
                user_data_dir=self.profile_dir,
                headless=self.headless,
                slow_mo=self.slow_mo,
                viewport={"width": 1366, "height": 768},
                locale="en-US",
                timezone_id="America/New_York",
            )
        else:
            self._browser = self._playwright.chromium.launch(
                headless=self.headless,
                slow_mo=self.slow_mo,
            )
            self._context = self._browser.new_context(
                viewport={"width": 1366, "height": 768},
                locale="en-US",
                timezone_id="America/New_York",
            )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._context is not None:
            self._context.close()
        if self._browser is not None:
            self._browser.close()
        if self._playwright is not None:
            self._playwright.stop()

    @property
    def context(self) -> BrowserContext:
        if self._context is None:
            raise RuntimeError("Browser context is not initialized")
        return self._context

    def new_page(self) -> Page:
        page = self.context.new_page()
        page.set_default_timeout(self.timeout_ms)
        return page

    def pause(self, min_ms: int = 200, max_ms: int = 850) -> None:
        time.sleep(self.random.uniform(min_ms, max_ms) / 1000.0)

    def prepare_page(self, page: Page, url: str, readiness_selectors: Iterable[str]) -> None:
        page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
        self.pause(300, 900)
        self._handle_common_popups(page)
        self._micro_mouse_move(page)
        self._progressive_scroll(page)
        self._wait_for_readiness(page, readiness_selectors)
        self.pause(250, 700)

    def _wait_for_readiness(self, page: Page, selectors: Iterable[str]) -> None:
        for timeout in (2500, 5000, 9000):
            for selector in selectors:
                try:
                    page.wait_for_selector(selector, timeout=timeout, state="attached")
                    return
                except Exception:
                    continue

    def _handle_common_popups(self, page: Page) -> None:
        try:
            page.evaluate(
                """() => {
                    const clickByPattern = (patterns) => {
                        const nodes = [...document.querySelectorAll("button, a, [role='button']")];
                        for (const node of nodes) {
                            const text = (node.innerText || node.textContent || "").trim();
                            if (!text) continue;
                            if (patterns.some((re) => re.test(text))) {
                                node.click();
                                return true;
                            }
                        }
                        return false;
                    };

                    clickByPattern([/accept all/i, /^accept$/i, /allow all/i, /i agree/i, /got it/i]);
                    clickByPattern([/^close$/i, /^\u00d7$/, /no thanks/i, /dismiss/i]);
                }"""
            )
        except Exception:
            pass
        self.pause(120, 350)

    def _micro_mouse_move(self, page: Page) -> None:
        viewport = page.viewport_size or {"width": 1366, "height": 768}
        x_start = self.random.randint(40, max(50, viewport["width"] // 3))
        y_start = self.random.randint(40, max(50, viewport["height"] // 2))
        x_end = self.random.randint(viewport["width"] // 3, viewport["width"] - 40)
        y_end = self.random.randint(viewport["height"] // 3, viewport["height"] - 40)
        try:
            page.mouse.move(x_start, y_start)
            page.mouse.move(x_end, y_end, steps=self.random.randint(12, 30))
        except Exception:
            return
        self.pause(80, 220)

    def _progressive_scroll(self, page: Page) -> None:
        try:
            total_height = page.evaluate(
                "() => Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)"
            )
            if not isinstance(total_height, int) or total_height <= 0:
                return
            covered = 0
            while covered < total_height:
                step = self.random.randint(260, 760)
                covered += step
                page.mouse.wheel(0, step)
                self.pause(90, 280)
                if self.random.random() < 0.13:
                    page.mouse.wheel(0, -self.random.randint(50, 160))
                    self.pause(60, 180)
            page.mouse.wheel(0, -self.random.randint(120, 260))
            self.pause(80, 180)
        except Exception:
            return
