from apps.wms.login import login_with_system
from core.logging import get_logger


log = get_logger(__name__)


async def login(page, config, login_wait_ms: int) -> bool:
    """登录 OMS 后台并等待进入业务首页。

    config 提供站点、账号、密码和登录路径；login_wait_ms 是自动登录失败后
    留给人工处理验证码的等待窗口。返回 True 表示已离开登录页。
    """
    return await login_with_system(page, config, login_wait_ms, "OMS")
