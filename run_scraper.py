from __future__ import annotations

import argparse
import json


def str_to_bool(value: str) -> bool:
    lowered = value.strip().lower()
    if lowered in {"1", "true", "yes", "y", "on"}:
        return True
    if lowered in {"0", "false", "no", "n", "off"}:
        return False
    raise argparse.ArgumentTypeError(f"Invalid boolean value: {value}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Playwright product scraper with domain adapters and JSON/CSV export."
    )
    parser.add_argument("--input", default="URLs.txt", help="Path to URLs list")
    parser.add_argument(
        "--json-out", default="outputs/products.json", help="JSON output path"
    )
    parser.add_argument("--csv-out", default="outputs/products.csv", help="CSV output path")
    parser.add_argument(
        "--report-out", default="outputs/run_report.json", help="Run report path"
    )
    parser.add_argument(
        "--errors-dir",
        default="outputs/errors",
        help="Directory for error screenshots and HTML snapshots",
    )
    parser.add_argument(
        "--headless",
        type=str_to_bool,
        default=True,
        help="Run browser headless (true/false)",
    )
    parser.add_argument(
        "--slow-mo",
        type=int,
        default=0,
        help="Playwright slow motion in ms between actions",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=45000,
        help="Per-action timeout in milliseconds",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=1,
        help="Retries per URL after the first attempt",
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed for repeatability")
    parser.add_argument(
        "--profile-dir",
        default=None,
        help="Persistent Playwright user data directory for session reuse",
    )
    parser.add_argument(
        "--inter-url-delay-min-ms",
        type=int,
        default=1500,
        help="Minimum delay between URLs in milliseconds",
    )
    parser.add_argument(
        "--inter-url-delay-max-ms",
        type=int,
        default=4500,
        help="Maximum delay between URLs in milliseconds",
    )
    parser.add_argument(
        "--warmup-url",
        default=None,
        help="Optional URL to open once before batch scraping (manual warm-up)",
    )
    parser.add_argument(
        "--warmup-wait-seconds",
        type=int,
        default=45,
        help="Wait time in seconds when warm-up prompt is not interactive",
    )
    parser.add_argument(
        "--warmup-prompt",
        type=str_to_bool,
        default=True,
        help="Prompt for Enter after warm-up page when interactive and headed",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    from scraper.runner import ScraperRunner

    runner = ScraperRunner(
        input_path=args.input,
        json_out=args.json_out,
        csv_out=args.csv_out,
        report_out=args.report_out,
        errors_dir=args.errors_dir,
        headless=args.headless,
        slow_mo=args.slow_mo,
        timeout_ms=args.timeout_ms,
        retries=args.retries,
        seed=args.seed,
        profile_dir=args.profile_dir,
        inter_url_delay_min_ms=args.inter_url_delay_min_ms,
        inter_url_delay_max_ms=args.inter_url_delay_max_ms,
        warmup_url=args.warmup_url,
        warmup_wait_seconds=args.warmup_wait_seconds,
        warmup_prompt=args.warmup_prompt,
    )
    summary = runner.run()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
