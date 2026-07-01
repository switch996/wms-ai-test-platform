from pathlib import Path

from core.logging import get_logger


log = get_logger(__name__)

LOGIN_READY_SELECTOR = "input[type='text'], input[type='password'], button.el-button--primary"


async def login(page, config, login_wait_ms: int) -> bool:
    """登录 WMS 后台并等待进入业务首页。
    config 提供站点、账号、密码和登录路径；login_wait_ms 是自动登录失败后
    留给人工处理验证码的等待窗口。返回 True 表示已离开登录页。
    """
    return await login_with_system(page, config, login_wait_ms, "WMS")


async def login_with_system(page, config, login_wait_ms: int, system_name: str, auth_dir: str | Path = "artifacts/auth") -> bool:
    """按指定系统名称执行后台登录。
    system_name 用于区分 WMS/OMS 登录日志；其余参数含义与 login 一致。
    返回 True 表示已离开登录页。
    """
    login_url = f"{config.base_url.rstrip('/')}/{config.login_path.lstrip('/')}"
    log.info("开始登录 %s, account:%s, loginUrl:%s", system_name, config.username, login_url)
    await page.goto(login_url)
    log.info("登录页已打开, system:%s, currentUrl:%s", system_name, page.url)
    await _wait_login_form_ready(page)
    await _fill_first_visible(
        page,
        [
            "input[name='username']",
            "input[placeholder='请输入用户账号']",
            "input[placeholder*='账号']",
            "input[type='text']",
            "#username",
        ],
        config.username,
        "username",
    )
    await _fill_first_visible(
        page,
        [
            "input[name='password']",
            "input[placeholder='请输入密码']",
            "input[placeholder*='密码']",
            "input[type='password']",
            "#password",
        ],
        config.password,
        "password",
    )
    await _click_first_visible(
        page,
        [
            "button[type='submit']",
            "button.el-button--primary",
            ".el-button.el-button--primary",
            "button:has-text('登录')",
            ".el-button:has-text('登录')",
            "button:has-text('Login')",
        ],
        system_name,
    )
    await page.wait_for_timeout(1000)
    log.info("已执行登录点击, system:%s, currentUrl:%s", system_name, page.url)
    ok = await _wait_logged_in(page, login_wait_ms)
    if ok:
        await _save_storage_state(page, config, Path(auth_dir))
        log.info("登录成功, system:%s, account:%s", system_name, config.username)
    return ok


async def _wait_login_form_ready(page):
    """等待登录表单控件渲染完成，避免页面骨架已到但表单尚未挂载。"""
    try:
        log.info("等待登录表单渲染完成, selector:%s", LOGIN_READY_SELECTOR)
        await page.wait_for_selector(LOGIN_READY_SELECTOR, timeout=10000)
    except Exception as exc:
        log.error("等待登录表单渲染失败, selector:%s, err:%s", LOGIN_READY_SELECTOR, exc, exc_info=True)


async def _save_storage_state(page, config, auth_dir: Path):
    auth_dir.mkdir(parents=True, exist_ok=True)
    system = getattr(config, "system", "").lower() or "system"
    env = getattr(config, "env", "").lower() or "env"
    path = auth_dir / f"{system}_{env}.json"
    try:
        await page.context.storage_state(path=path)
    except Exception as exc:
        log.error("登录态落盘失败, system:%s, env:%s, err:%s", system.upper(), env, exc, exc_info=True)


async def _fill_first_visible(page, selectors: list[str], value: str, field_name: str):
    for selector in selectors:
        locator = page.locator(selector).first
        if await locator.count():
            await locator.fill(value)
            log.info("登录字段已填充, field:%s, selector:%s", field_name, selector)
            return
    log.error("未找到登录字段, field:%s", field_name)


async def _click_first_visible(page, selectors: list[str], system_name: str):
    for selector in selectors:
        locator = page.locator(selector).first
        if await locator.count():
            await locator.click()
            log.info("登录按钮已点击, system:%s, selector:%s", system_name, selector)
            return
    log.error("未找到登录按钮, system:%s", system_name)


async def _wait_logged_in(page, login_wait_ms: int) -> bool:
    try:
        await _wait_for_login_success(page, login_wait_ms)
        return True
    except Exception:
        print(f"请在浏览器内手动完成登录，倒计时 {login_wait_ms // 1000}s")
        try:
            await _wait_for_login_success(page, login_wait_ms)
            return True
        except Exception:
            return False


async def _wait_for_login_success(page, login_wait_ms: int):
    success_expression = """
    () => {
      const path = location.pathname.toLowerCase();
      const stillLogin = path.endsWith('/login') || path.endsWith('/auth/login');
      return Boolean(document.querySelector('.el-menu,.sidebar,.layout,.app-main')) || !stillLogin;
    }
    """
    try:
        log.info("等待应用壳出现, selector:.el-menu,.sidebar,.layout,.app-main")
        await page.wait_for_selector(".el-menu,.sidebar,.layout,.app-main", timeout=login_wait_ms)
        return
    except Exception:
        log.info("应用壳未出现，回退为 URL/DOM 条件等待, currentUrl:%s", page.url)
        await page.wait_for_function(success_expression, timeout=login_wait_ms)
