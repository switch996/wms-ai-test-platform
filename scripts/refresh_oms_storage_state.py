"""刷新 OMS UAT 登录态并落盘到 artifacts/auth/oms_uat.json。"""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.oms.login import login
from core.browser import launch_context
from core.config import load_env


async def main() -> None:
    """使用 .env 中的 OMS UAT 配置重新登录并保存最新 storage state。"""
    config = load_env("oms", "uat", headed=True)
    auth_path = Path("artifacts/auth/oms_uat.json")
    async with launch_context(headless=config.headless, timeout_ms=config.timeout_ms) as handle:
        ok = await login(handle.page, config, login_wait_ms=30000)
        print(f"login_ok={ok}")
        print(f"auth_path={auth_path}")


if __name__ == "__main__":
    asyncio.run(main())
