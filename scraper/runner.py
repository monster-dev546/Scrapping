from __future__ import annotations

import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from scraper.adapters import build_adapters, resolve_adapter
from scraper.browser import HumanBrowser
from scraper.exporters import export_products_csv, export_products_json, export_run_report
from scraper.models import ProductData, UrlRunReport
from scraper.utils import detect_blocked_page, read_urls


class ScraperRunner:
    def __init__(
        self,
        *,
        input_path: str,
        json_out: str,
        csv_out: str,
        report_out: str,
        errors_dir: str,
        headless: bool,
        slow_mo: int,
        timeout_ms: int,
        retries: int,
        seed: int | None,
        profile_dir: str | None,
        inter_url_delay_min_ms: int,
        inter_url_delay_max_ms: int,
        warmup_url: str | None,
        warmup_wait_seconds: int,
        warmup_prompt: bool,
    ) -> None:
        self.input_path = input_path
        self.json_out = json_out
        self.csv_out = csv_out
        self.report_out = report_out
        self.errors_dir = Path(errors_dir)
        self.headless = headless
        self.slow_mo = slow_mo
        self.timeout_ms = timeout_ms
        self.retries = retries
        self.seed = seed
        self.profile_dir = profile_dir
        self.inter_url_delay_min_ms = max(0, inter_url_delay_min_ms)
        self.inter_url_delay_max_ms = max(0, inter_url_delay_max_ms)
        if self.inter_url_delay_max_ms < self.inter_url_delay_min_ms:
            self.inter_url_delay_min_ms, self.inter_url_delay_max_ms = (
                self.inter_url_delay_max_ms,
                self.inter_url_delay_min_ms,
            )
        self.warmup_url = warmup_url
        self.warmup_wait_seconds = max(1, warmup_wait_seconds)
        self.warmup_prompt = warmup_prompt
        self.adapters = build_adapters()
        self.random = random.Random(seed)

    def run(self) -> dict:
        urls = read_urls(self.input_path)
        started = datetime.now(timezone.utc).isoformat()
        products: list[ProductData] = []
        report_entries: list[UrlRunReport] = []
        success_count = 0
        failed_count = 0

        self.errors_dir.mkdir(parents=True, exist_ok=True)

        with HumanBrowser(
            headless=self.headless,
            slow_mo=self.slow_mo,
            timeout_ms=self.timeout_ms,
            seed=self.seed,
            profile_dir=self.profile_dir,
        ) as browser:
            self._run_optional_warmup(browser)

            for idx, url in enumerate(urls):
                if idx > 0 and self.inter_url_delay_max_ms > 0:
                    self._pause_between_urls()

                adapter = resolve_adapter(url, self.adapters)
                start_time = time.perf_counter()
                last_error: str | None = None
                screenshot_path: str | None = None
                html_path: str | None = None

                for attempt in range(1, self.retries + 2):
                    page = browser.new_page()
                    try:
                        browser.prepare_page(page, url, adapter.readiness_selectors)
                        block_reason = detect_blocked_page(page)
                        if block_reason:
                            raise RuntimeError(f"Blocked/interstitial page detected ({block_reason})")
                        product = adapter.extract(page, url)
                        products.append(product)
                        success_count += 1
                        duration = time.perf_counter() - start_time
                        report_entries.append(
                            UrlRunReport(
                                url=url,
                                adapter=adapter.name,
                                status="success",
                                attempts=attempt,
                                duration_seconds=round(duration, 3),
                                missing_fields=product.missing_fields,
                            )
                        )
                        break
                    except Exception as exc:
                        last_error = str(exc)
                        base_name = self._safe_stem(url)
                        screenshot_path = str(
                            self.errors_dir / f"{base_name}.attempt{attempt}.png"
                        )
                        html_path = str(self.errors_dir / f"{base_name}.attempt{attempt}.html")
                        try:
                            page.screenshot(path=screenshot_path, full_page=True)
                        except Exception:
                            screenshot_path = None
                        try:
                            html_content = page.content()
                            Path(html_path).write_text(html_content, encoding="utf-8")
                        except Exception:
                            html_path = None
                        if attempt <= self.retries:
                            backoff = min(4, 2**attempt)
                            time.sleep(backoff)
                            continue

                        failed_count += 1
                        duration = time.perf_counter() - start_time
                        report_entries.append(
                            UrlRunReport(
                                url=url,
                                adapter=adapter.name,
                                status="failed",
                                attempts=attempt,
                                duration_seconds=round(duration, 3),
                                error=last_error,
                                screenshot_path=screenshot_path,
                                html_path=html_path,
                            )
                        )
                    finally:
                        page.close()

        finished = datetime.now(timezone.utc).isoformat()
        export_products_json(products, self.json_out)
        export_products_csv(products, self.csv_out)
        export_run_report(
            path=self.report_out,
            started_at=started,
            finished_at=finished,
            total_urls=len(urls),
            success_count=success_count,
            failed_count=failed_count,
            entries=report_entries,
        )

        return {
            "started_at": started,
            "finished_at": finished,
            "total_urls": len(urls),
            "success_count": success_count,
            "failed_count": failed_count,
            "json_out": self.json_out,
            "csv_out": self.csv_out,
            "report_out": self.report_out,
            "errors_dir": str(self.errors_dir),
        }

    def _pause_between_urls(self) -> None:
        delay_ms = self.random.randint(
            self.inter_url_delay_min_ms, self.inter_url_delay_max_ms
        )
        time.sleep(delay_ms / 1000.0)

    def _run_optional_warmup(self, browser: HumanBrowser) -> None:
        if not self.warmup_url:
            return

        page = browser.new_page()
        try:
            page.goto(self.warmup_url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            browser.pause(500, 1200)

            should_prompt = (
                self.warmup_prompt and not self.headless and sys.stdin.isatty()
            )
            if should_prompt:
                message = (
                    "\nWarm-up page opened.\n"
                    "Complete any manual checks/challenges in the browser,\n"
                    "then press Enter here to start scraping: "
                )
                try:
                    input(message)
                except EOFError:
                    time.sleep(self.warmup_wait_seconds)
            else:
                time.sleep(self.warmup_wait_seconds)
        finally:
            page.close()

    @staticmethod
    def _safe_stem(url: str) -> str:
        safe = "".join(ch if ch.isalnum() else "_" for ch in url)
        return safe[:160]
