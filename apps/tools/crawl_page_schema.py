from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import importlib
import json
from pathlib import Path
import traceback
from typing import Callable, Iterable
from urllib.parse import urlparse

from apps.tools.schema_extractor import enrich_schema_with_network_evidence, extract, safe_schema_filename, structural_schema_hash
from core.config import load_env
from core.logging import get_logger


log = get_logger(__name__)


@dataclass(frozen=True)
class Route:
    """待抓取页面路由。"""

    menu_path: list[str]
    route: str
    url: str


@dataclass(frozen=True)
class CrawlArgs:
    """页面 Schema 抓取编排参数。"""

    system: str
    base_url: str
    out_dir: Path
    resume: bool = False
    account: str = ""
    screenshot_dir: Path | None = None


def crawl_routes(
    args: CrawlArgs,
    routes: Iterable[Route],
    schema_loader: Callable[[Route], dict],
    screenshot_saver: Callable[[Route, Path], None] | None = None,
    max_attempts: int = 1,
) -> dict:
    """按路由列表抓取 Schema 并写入单页 JSON 与汇总清单。

    args 提供系统、站点、输出目录和断点续爬开关；routes 是已发现的可访问
    页面；schema_loader 封装具体页面抓取逻辑。返回 `_index.json` 同结构汇总。
    """
    args.out_dir.mkdir(parents=True, exist_ok=True)
    captured_at = _now()
    route_items = []
    succeeded = 0
    failed = 0
    interrupted = False

    for route in routes:
        filename = safe_schema_filename(route.menu_path, route.route)
        file_path = args.out_dir / filename
        if args.resume and file_path.exists():
            route_items.append(_route_index_item(route, filename, "skipped", {}, None))
            succeeded += 1
            continue

        log.info(
            "开始抓取页面 schema, system:%s, route:%s, menuPath:%s",
            args.system.upper(),
            route.route,
            "/".join(route.menu_path),
        )
        try:
            schema = _load_schema_with_retry(route, schema_loader, max_attempts)
            schema.setdefault("schemaVersion", "1.0")
            schema.setdefault("system", args.system.upper())
            schema.setdefault("capturedAt", captured_at)
            schema.setdefault("menuPath", route.menu_path)
            schema.setdefault("route", route.route)
            schema.setdefault("url", route.url)
            _write_json(file_path, schema)
            route_items.append(_route_index_item(route, filename, "ok", schema, None))
            succeeded += 1
            log.info(
                "页面 schema 抓取完成, route:%s, fieldCount:%d, columnCount:%d, buttonCount:%d",
                route.route,
                len(schema.get("searchForm", {}).get("fields", [])),
                len(schema.get("table", {}).get("columns", [])),
                len(schema.get("toolbar", [])),
            )
        except KeyboardInterrupt:
            failed += 1
            interrupted = True
            route_items.append(_route_index_item(route, filename, "interrupted", {}, "用户中断页面 schema 抓取"))
            log.info("用户中断页面 schema 抓取, route:%s", route.route)
            break
        except Exception as exc:
            failed += 1
            error = f"{type(exc).__name__}: {exc}"
            screenshot = _save_failure_screenshot(args.screenshot_dir or args.out_dir, route, screenshot_saver)
            route_items.append(_route_index_item(route, filename, "error", {}, error, screenshot))
            log.error("页面 schema 抓取失败, route:%s, err:%s", route.route, exc, exc_info=True)

    summary = {
        "system": args.system.upper(),
        "capturedAt": captured_at,
        "baseUrl": args.base_url,
        "account": args.account,
        "totalRoutes": len(route_items),
        "succeeded": succeeded,
        "failed": failed,
        "interrupted": interrupted,
        "routes": route_items,
    }
    _write_json(args.out_dir / "_index.json", summary)
    return summary


async def run_async(parsed_args: argparse.Namespace) -> int:
    """执行真实浏览器抓取流程，返回进程退出码。"""
    config = load_env(
        system=parsed_args.system,
        env=parsed_args.env,
        url_override=parsed_args.url,
        login_path_override=parsed_args.login_path,
        headed=parsed_args.headed,
    )
    from core.browser import launch_context

    login_module = importlib.import_module(f"apps.{config.system}.login")
    menu_module = importlib.import_module(f"apps.{config.system}.menu_walker")

    out_dir = Path(parsed_args.out_dir or Path("page_schema") / config.system)
    auth_state = Path("artifacts/auth") / f"{config.system}_{config.env}.json"
    run_id = datetime.now().strftime("%Y%m%d%H%M%S")
    screenshot_dir = Path("artifacts") / run_id
    async with launch_context(config.headless, config.timeout_ms, auth_state) as browser_ctx:
        page = browser_ctx.page
        ok = await login_module.login(page, config, parsed_args.login_wait_ms)
        if not ok:
            log.error("登录失败, system:%s, account:%s", config.system.upper(), config.username)
            return 1
        log.info("登录阶段完成, system:%s, currentUrl:%s", config.system.upper(), page.url)
        include = _load_filter_keywords(parsed_args.include, parsed_args.include_file)
        exclude = _load_filter_keywords(parsed_args.exclude, parsed_args.exclude_file)
        routes = await menu_module.discover_routes(
            page,
            include=include,
            exclude=exclude,
            max_pages=parsed_args.max_pages,
            base_url=config.base_url,
        )
        log.info("菜单发现阶段完成, system:%s, routeCount:%d", config.system.upper(), len(routes))

        async def load_schema(route: Route) -> dict:
            log.info("开始进入目标页面, route:%s, url:%s", route.route, route.url)
            network_evidence = await _capture_network_evidence(
                page=page,
                url=route.url,
                timeout_ms=config.timeout_ms,
                page_wait_ms=parsed_args.page_wait_ms,
            )
            log.info("目标页面已稳定, route:%s, currentUrl:%s", route.route, page.url)
            schema = await extract(
                page,
                {
                    "system": config.system,
                    "route": route.route,
                    "url": route.url,
                    "menuPath": route.menu_path,
                },
            )
            if network_evidence:
                enrich_schema_with_network_evidence(schema, network_evidence)
                schema["networkEvidence"] = _strip_network_payloads(network_evidence)
            return schema

        summary = await _crawl_routes_async(
            CrawlArgs(config.system, config.base_url, out_dir, parsed_args.resume, config.username, screenshot_dir),
            routes,
            load_schema,
            lambda route, path: page.screenshot(path=path, full_page=True),
            max_attempts=3,
        )
    if summary.get("interrupted"):
        return 130
    return 0 if summary["failed"] == 0 else 2


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析页面 Schema 抓取 CLI 参数。"""
    parser = argparse.ArgumentParser(description="抓取 WMS/OMS 页面 Schema")
    parser.add_argument("--system", choices=["wms", "oms"], required=True)
    parser.add_argument("--url")
    parser.add_argument("--env")
    parser.add_argument("--login-path")
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--login-wait-ms", type=int, default=30000)
    parser.add_argument("--page-wait-ms", type=int, default=3000)
    parser.add_argument("--max-pages", type=int, default=50)
    parser.add_argument("--include", action="append", default=[])
    parser.add_argument("--include-file")
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--exclude-file")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--out-dir")
    return parser.parse_args(argv)


def _load_filter_keywords(inline: list[str], file_path: str | None) -> list[str]:
    keywords = list(inline)
    if file_path:
        path = Path(file_path)
        if path.exists():
            keywords.extend(
                line.strip()
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.strip().startswith("#")
            )
    return keywords


def main(argv: list[str] | None = None) -> int:
    """页面 Schema 抓取命令行入口，返回进程退出码。"""
    try:
        return asyncio.run(run_async(parse_args(argv)))
    except KeyboardInterrupt:
        log.info("用户中断页面 schema 抓取")
        return 130
    except Exception:
        log.error("页面 schema 抓取任务异常退出, stack:%s", traceback.format_exc(), exc_info=True)
        return 1


async def _crawl_routes_async(
    args: CrawlArgs,
    routes: Iterable[Route],
    schema_loader: Callable[[Route], object],
    screenshot_saver: Callable[[Route, Path], object] | None = None,
    max_attempts: int = 1,
) -> dict:
    async_routes = list(routes)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    captured_at = _now()
    route_items = []
    succeeded = 0
    failed = 0
    interrupted = False
    for route in async_routes:
        filename = safe_schema_filename(route.menu_path, route.route)
        file_path = args.out_dir / filename
        if args.resume and file_path.exists():
            route_items.append(_route_index_item(route, filename, "skipped", {}, None))
            succeeded += 1
            continue
        try:
            schema = await _load_schema_with_retry_async(route, schema_loader, max_attempts)
            schema.setdefault("schemaVersion", "1.0")
            schema.setdefault("system", args.system.upper())
            schema.setdefault("capturedAt", captured_at)
            schema.setdefault("menuPath", route.menu_path)
            schema.setdefault("route", route.route)
            schema.setdefault("url", route.url)
            _write_json(file_path, schema)
            route_items.append(_route_index_item(route, filename, "ok", schema, None))
            succeeded += 1
        except KeyboardInterrupt:
            failed += 1
            interrupted = True
            route_items.append(_route_index_item(route, filename, "interrupted", {}, "用户中断页面 schema 抓取"))
            log.info("用户中断页面 schema 抓取, route:%s", route.route)
            break
        except Exception as exc:
            failed += 1
            screenshot = await _save_failure_screenshot_async(args.screenshot_dir or args.out_dir, route, screenshot_saver)
            route_items.append(_route_index_item(route, filename, "error", {}, f"{type(exc).__name__}: {exc}", screenshot))
            log.error("页面 schema 抓取失败, route:%s, err:%s", route.route, exc, exc_info=True)
    summary = {
        "system": args.system.upper(),
        "capturedAt": captured_at,
        "baseUrl": args.base_url,
        "account": args.account,
        "totalRoutes": len(route_items),
        "succeeded": succeeded,
        "failed": failed,
        "interrupted": interrupted,
        "routes": route_items,
    }
    _write_json(args.out_dir / "_index.json", summary)
    return summary


async def _capture_network_evidence(page, url: str, timeout_ms: int, page_wait_ms: int) -> list[dict]:
    responses = []
    allowed_netloc = urlparse(url).netloc

    def handle_response(response):
        try:
            request = response.request
            if request.resource_type in {"xhr", "fetch"}:
                responses.append(response)
        except Exception:
            return None
        return None

    page.on("response", handle_response)
    try:
        await page.goto(url, wait_until="networkidle", timeout=timeout_ms)
        await page.wait_for_timeout(page_wait_ms)
    finally:
        page.remove_listener("response", handle_response)
    return await _summarize_network_evidence(responses, allowed_netloc)


async def _summarize_network_evidence(responses: list[object], allowed_netloc: str) -> list[dict]:
    evidence = []
    seen = set()
    for response in responses:
        try:
            request = response.request
            content_type = str((response.headers or {}).get("content-type", ""))
            url = response.url
            if urlparse(url).netloc != allowed_netloc:
                continue
            method = request.method
            key = (method, url)
            if key in seen:
                continue
            seen.add(key)
            item = {
                "url": url,
                "method": method,
                "status": response.status,
                "resourceType": request.resource_type,
                "contentType": content_type,
            }
            request_payload = _parse_request_payload(getattr(request, "post_data", None))
            if request_payload is not None:
                item["requestPayload"] = request_payload
            if "json" in content_type.lower():
                try:
                    payload = await response.json()
                    item["_payload"] = payload
                    _merge_payload_summary(item, payload)
                except Exception as exc:
                    item["parseError"] = str(exc)
            evidence.append(item)
        except Exception:
            continue
    return evidence


def _merge_payload_summary(target: dict, payload):
    if isinstance(payload, dict):
        target["topKeys"] = list(payload.keys())[:20]
        for key in ("code", "msg", "message", "success", "total"):
            if key in payload and not isinstance(payload[key], (dict, list)):
                target[key] = payload[key]
        data = payload.get("data")
        if isinstance(data, dict):
            target["dataKeys"] = list(data.keys())[:20]
        elif isinstance(data, list):
            target["dataLen"] = len(data)
            if data and isinstance(data[0], dict):
                target["dataItemKeys"] = list(data[0].keys())[:20]
    elif isinstance(payload, list):
        target["listLen"] = len(payload)
        if payload and isinstance(payload[0], dict):
            target["listItemKeys"] = list(payload[0].keys())[:20]


def _strip_network_payloads(evidence_items: list[dict]) -> list[dict]:
    return [
        {key: value for key, value in item.items() if key != "_payload"}
        for item in evidence_items
    ]


def _parse_request_payload(post_data: str | None):
    if not post_data:
        return None
    try:
        return json.loads(post_data)
    except (TypeError, json.JSONDecodeError):
        return post_data


def _load_schema_with_retry(route: Route, schema_loader: Callable[[Route], dict], max_attempts: int) -> dict:
    attempts = max(1, max_attempts)
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return schema_loader(route)
        except Exception as exc:
            last_exc = exc
            if attempt < attempts:
                log.error("页面 schema 抓取重试, route:%s, attempt:%d, err:%s", route.route, attempt, exc, exc_info=True)
    raise last_exc if last_exc else RuntimeError("页面 schema 抓取失败")


async def _load_schema_with_retry_async(route: Route, schema_loader: Callable[[Route], object], max_attempts: int) -> dict:
    attempts = max(1, max_attempts)
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return await schema_loader(route)
        except Exception as exc:
            last_exc = exc
            if attempt < attempts:
                log.error("页面 schema 抓取重试, route:%s, attempt:%d, err:%s", route.route, attempt, exc, exc_info=True)
    raise last_exc if last_exc else RuntimeError("页面 schema 抓取失败")


def _route_index_item(
    route: Route,
    filename: str,
    status: str,
    schema: dict,
    error: str | None,
    screenshot: str | None = None,
) -> dict:
    item = {
        "menuPath": route.menu_path,
        "route": route.route,
        "file": filename,
        "status": status,
        "fieldCount": len(schema.get("searchForm", {}).get("fields", [])),
        "columnCount": len(schema.get("table", {}).get("columns", [])),
        "buttonCount": len(schema.get("toolbar", [])),
    }
    item.update(_selector_quality(schema))
    if schema:
        item["structuralHash"] = structural_schema_hash(schema)
    if error:
        item["error"] = error
    if screenshot:
        item["screenshot"] = screenshot
    return item


def _selector_quality(schema: dict) -> dict:
    selectors = []
    selectors.extend(_selectors_from_items(schema.get("searchForm", {}).get("fields", [])))
    selectors.extend(_selectors_from_items(schema.get("toolbar", [])))
    selectors.extend(_selectors_from_items(schema.get("table", {}).get("rowActions", [])))
    selectors.extend(_selectors_from_items(schema.get("tabs", [])))
    selectors.extend(_selectors_from_items(schema.get("modals", [])))
    selector_count = len(selectors)
    fragile_count = sum(1 for selector in selectors if selector.get("fragile"))
    return {
        "selectorCount": selector_count,
        "fragileSelectorCount": fragile_count,
        "fragileRate": round(fragile_count / selector_count, 4) if selector_count else 0,
    }


def _selectors_from_items(items: list[dict]) -> list[dict]:
    selectors = []
    for item in items:
        selector = item.get("selector")
        if isinstance(selector, dict):
            selectors.append(selector)
    return selectors


def _save_failure_screenshot(
    out_dir: Path,
    route: Route,
    screenshot_saver: Callable[[Route, Path], None] | None,
) -> str | None:
    if screenshot_saver is None:
        return None
    filename = safe_schema_filename(route.menu_path, route.route).replace(".json", ".png")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    screenshot_saver(route, path)
    return str(path)


async def _save_failure_screenshot_async(
    out_dir: Path,
    route: Route,
    screenshot_saver: Callable[[Route, Path], object] | None,
) -> str | None:
    if screenshot_saver is None:
        return None
    filename = safe_schema_filename(route.menu_path, route.route).replace(".json", ".png")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    result = screenshot_saver(route, path)
    if hasattr(result, "__await__"):
        await result
    return str(path)


def _write_json(path: Path, payload: dict):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


if __name__ == "__main__":
    raise SystemExit(main())
