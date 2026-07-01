from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path


@dataclass
class BrowserContextHandle:
    """Playwright 浏览器运行上下文。"""

    browser: object
    context: object
    page: object


@asynccontextmanager
async def launch_context(headless: bool, timeout_ms: int, storage_state: str | Path | None = None):
    """启动 Chromium 并返回页面 Schema 抓取所需的浏览器上下文。"""
    from playwright.async_api import async_playwright

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=headless)
    context = await browser.new_context(**build_context_options(storage_state))
    context.set_default_timeout(timeout_ms)
    page = await context.new_page()
    try:
        yield BrowserContextHandle(browser=browser, context=context, page=page)
    finally:
        await context.close()
        await browser.close()
        await playwright.stop()


def build_context_options(storage_state: str | Path | None) -> dict:
    """根据已保存登录态生成 Playwright context 参数。

    storage_state 指向 artifacts/auth 下的登录态文件；文件存在时返回可传给
    browser.new_context 的参数，不存在时返回空字典。
    """
    if not storage_state:
        return {}
    path = Path(storage_state)
    if not path.exists():
        return {}
    return {"storage_state": str(path)}
