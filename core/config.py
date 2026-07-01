from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
import os


@dataclass(frozen=True)
class Credentials:
    """系统登录账号凭据。"""

    username: str
    password: str


@dataclass(frozen=True)
class CrawlerConfig:
    """页面 Schema 抓取任务的运行配置。"""

    system: str
    env: str
    base_url: str
    username: str
    password: str
    login_path: str
    headless: bool
    timeout_ms: int

    @property
    def credentials(self) -> Credentials:
        """返回登录所需的账号凭据。"""
        return Credentials(username=self.username, password=self.password)


def load_env(
    system: str,
    env: str | None = None,
    env_file: str | Path = ".env",
    url_override: str | None = None,
    login_path_override: str | None = None,
    headed: bool = False,
) -> CrawlerConfig:
    """按系统和环境读取页面 Schema 抓取配置。

    system 用于选择 WMS/OMS 配置前缀，env 用于选择 dev/sit/uat/prod 环境。
    url_override 和 headed 来自 CLI 参数，优先级高于 .env。返回可直接传给
    登录、浏览器和菜单遍历模块的配置对象。
    """
    normalized_system = system.lower()
    values = _load_dotenv(Path(env_file))
    merged = {**os.environ, **values}
    selected_env = (env or merged.get("AI_TEST_ENV") or "uat").lower()
    prefix = f"{normalized_system.upper()}_{selected_env.upper()}"

    base_url = url_override or merged.get(f"{prefix}_BASE_URL")
    if not base_url:
        raise ValueError(f"缺少必填配置: {prefix}_BASE_URL")

    timeout_key = f"AI_TEST_{selected_env.upper()}_TIMEOUT_MS"
    timeout_ms = int(merged.get(timeout_key, "30000"))
    headless = False if headed else _parse_bool(merged.get(f"{prefix}_HEADLESS"), default=True)

    return CrawlerConfig(
        system=normalized_system,
        env=selected_env,
        base_url=base_url.rstrip("/"),
        username=merged.get(f"{prefix}_USERNAME", ""),
        password=merged.get(f"{prefix}_PASSWORD", ""),
        login_path=login_path_override or merged.get(f"{prefix}_LOGIN_PATH", "/login"),
        headless=headless,
        timeout_ms=timeout_ms,
    )


def _load_dotenv(path: Path) -> Mapping[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}
