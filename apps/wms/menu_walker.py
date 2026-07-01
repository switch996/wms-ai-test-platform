import json
from urllib.parse import urljoin

from apps.tools.crawl_page_schema import Route
from apps.tools.menu_parser import discover_routes_from_html
from core.logging import get_logger


log = get_logger(__name__)

WMS_NAV_MENU_API = "/wms/manage/user_menu/get_nav_menu_two_levels"


async def discover_routes(page, include: list[str], exclude: list[str], max_pages: int, base_url: str):
    """发现 WMS 当前账号可访问的菜单叶子路由。"""
    log.info("开始发现菜单路由, system:WMS, maxPages:%d", max_pages)
    await page.wait_for_selector(".el-menu", timeout=30000)

    routes = await discover_routes_by_session_menu(page, include, exclude, max_pages, base_url)
    if routes:
        log.info("菜单路由发现完成, system:WMS, routeCount:%d", len(routes))
        return routes

    routes = await discover_routes_by_nav_menu_api(page, include, exclude, max_pages, base_url)
    if routes:
        log.info("菜单路由发现完成, system:WMS, routeCount:%d", len(routes))
        return routes

    matched_include = await expand_lazy_menus(page, include)
    html = await page.content()
    routes = discover_routes_from_html(html, base_url, include, exclude, max_pages)
    if not routes:
        routes = await discover_routes_by_click(page, include, exclude, max_pages, matched_include)
    log.info("菜单路由发现完成, system:WMS, routeCount:%d", len(routes))
    return routes


async def discover_routes_by_session_menu(
    page,
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
) -> list[Route]:
    """优先从前端会话缓存的 menuList 读取完整菜单。"""
    if not hasattr(page, "evaluate"):
        return []
    try:
        payload = await page.evaluate(
            """
            () => {
              const raw = localStorage.getItem('WMS_SESSION');
              if (!raw) {
                return null;
              }
              try {
                return JSON.parse(raw);
              } catch (error) {
                return raw;
              }
            }
            """
        )
    except Exception as exc:
        log.error("读取本地会话菜单失败, storageKey:WMS_SESSION, err:%s", exc, exc_info=True)
        return []

    routes = _routes_from_session_payload(payload, include, exclude, max_pages, base_url)
    if routes:
        log.info("本地会话发现路由完成, storageKey:WMS_SESSION, routeCount:%d", len(routes))
    return routes


async def discover_routes_by_nav_menu_api(
    page,
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
) -> list[Route]:
    """优先通过 WMS 菜单接口直接发现路由，避免依赖折叠菜单弹层结构。"""
    if not hasattr(page, "evaluate"):
        return []
    try:
        payload = await page.evaluate(
            """
            async apiPath => {
              const response = await fetch(apiPath, {
                credentials: 'include',
                headers: {
                  Accept: 'application/json, text/plain, */*'
                }
              });
              if (!response.ok) {
                return {
                  __fetchOk: false,
                  status: response.status,
                  body: await response.text()
                };
              }
              return await response.json();
            }
            """,
            WMS_NAV_MENU_API,
        )
    except Exception as exc:
        log.error("调用菜单接口发现路由失败, api:%s, err:%s", WMS_NAV_MENU_API, exc, exc_info=True)
        return []

    if isinstance(payload, dict) and payload.get("__fetchOk") is False:
        log.error(
            "菜单接口返回失败, api:%s, status:%s, body:%s",
            WMS_NAV_MENU_API,
            payload.get("status"),
            str(payload.get("body", ""))[:500],
        )
        return []

    routes = _routes_from_nav_menu_payload(payload, include, exclude, max_pages, base_url)
    if routes:
        log.info("菜单接口发现路由完成, api:%s, routeCount:%d", WMS_NAV_MENU_API, len(routes))
    return routes


async def expand_lazy_menus(page, include: list[str] | None = None, max_rounds: int = 3) -> bool:
    """展开可能懒加载的左侧菜单分组。"""
    matched_include = False
    if include:
        matched_include = await expand_matching_menus(page, include)
        if matched_include:
            return True
    for round_no in range(1, max_rounds + 1):
        locator = page.locator(".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible")
        count = await locator.count()
        if count == 0:
            return matched_include
        log.info("展开懒加载菜单, round:%d, count:%d", round_no, count)
        for _ in range(count):
            current = page.locator(".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible").first
            if await current.count() == 0:
                return matched_include
            await current.click(timeout=3000)
            await page.wait_for_timeout(300)
    return matched_include


async def expand_matching_menus(page, include: list[str]) -> bool:
    """按关键字展开目标菜单分组，返回是否命中过至少一个分组。"""
    if not hasattr(page, "evaluate_handle"):
        return False
    try:
        await page.wait_for_selector(".el-sub-menu__title span", timeout=10000, state="attached")
    except Exception:
        return False
    matched = False
    for keyword in include:
        match_count = await page.evaluate(
            """
            keyword => [...document.querySelectorAll('.el-sub-menu__title')]
              .filter(title => title.textContent && title.textContent.includes(keyword)).length
            """,
            keyword,
        )
        log.info("按关键字查找菜单, keyword:%s, matchCount:%d", keyword, match_count)
        handle = await page.evaluate_handle(
            """
            keyword => {
              const titles = [...document.querySelectorAll('.el-sub-menu__title')];
              return titles.find(title => title.textContent && title.textContent.includes(keyword)) || null;
            }
            """,
            keyword,
        )
        element = handle.as_element()
        if element is None:
            continue
        try:
            log.info("按关键字展开菜单, keyword:%s", keyword)
            await element.click(timeout=3000)
            await page.wait_for_timeout(500)
            matched = True
        except Exception as exc:
            log.error("按关键字展开菜单失败, keyword:%s, err:%s", keyword, exc, exc_info=True)
    return matched


async def discover_routes_by_click(
    page,
    include: list[str],
    exclude: list[str],
    max_pages: int,
    matched_include: bool = False,
) -> list[Route]:
    """通过点击可见菜单项兜底发现路由。"""
    routes: list[Route] = []
    seen_routes: set[str] = set()
    if include and not matched_include:
        matched_include = await expand_matching_menus(page, include)
        if matched_include:
            await page.wait_for_timeout(500)

    texts = await _visible_menu_texts(page, matched_include)
    log.info("点击兜底发现菜单, matchedInclude:%s, visibleItemCount:%d", matched_include, len(texts))
    for text in texts:
        if include and not matched_include and not any(keyword in text for keyword in include):
            continue
        if exclude and any(keyword in text for keyword in exclude):
            continue
        if matched_include:
            await _ensure_include_menu_visible(page, include)
        item = await _find_clickable_item(page, text, matched_include)
        if item is None:
            log.error("菜单点击发现路由失败, menu:%s, err:%s", text, "menu item not found")
            continue
        before_url = page.url
        try:
            await item.click(timeout=3000)
            await page.wait_for_timeout(500)
        except Exception as exc:
            log.error("菜单点击发现路由失败, menu:%s, err:%s", text, exc, exc_info=True)
            continue
        route = _route_from_url(page.url)
        if route and route not in seen_routes:
            seen_routes.add(route)
            routes.append(Route(menu_path=[text], route=route, url=page.url))
        if len(routes) >= max_pages:
            break
        if page.url != before_url:
            await page.wait_for_timeout(200)
    return routes


def _routes_from_nav_menu_payload(
    payload: dict | str | None,
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
) -> list[Route]:
    if payload is None:
        return []
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            return []
    if not isinstance(payload, dict):
        return []
    return _routes_from_menu_nodes(payload.get("data") or [], include, exclude, max_pages, base_url)


def _routes_from_session_payload(
    payload: dict | str | None,
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
) -> list[Route]:
    if payload is None:
        return []
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            return []
    if not isinstance(payload, dict):
        return []
    return _routes_from_menu_nodes(payload.get("menuList") or [], include, exclude, max_pages, base_url)


def _routes_from_menu_nodes(
    nodes: list[dict],
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
) -> list[Route]:
    routes: list[Route] = []
    seen_routes: set[str] = set()
    for group in nodes:
        group_name = _menu_name(group)
        for child in group.get("children") or []:
            route = str(child.get("path") or "").strip()
            text = _menu_name(child)
            if not route or not text:
                continue
            if not route.startswith("/"):
                route = f"/{route.lstrip('/')}"
            haystack = " ".join(part for part in [group_name, text, route] if part)
            if include and not any(keyword in haystack for keyword in include):
                continue
            if exclude and any(keyword in haystack for keyword in exclude):
                continue
            if route in seen_routes:
                continue
            seen_routes.add(route)
            routes.append(
                Route(
                    menu_path=[text],
                    route=route,
                    url=urljoin(f"{base_url.rstrip('/')}/", route.lstrip("/")),
                )
            )
            if len(routes) >= max_pages:
                return routes
    return routes


def _menu_name(item: dict) -> str:
    return str(item.get("name") or item.get("nameEn") or "").strip()


async def _visible_menu_texts(page, matched_include: bool) -> list[str]:
    locator = await _menu_items_locator(page, matched_include)
    count = await locator.count()
    texts: list[str] = []
    for index in range(count):
        text = (await locator.nth(index).inner_text()).strip()
        if text:
            texts.append(text)
    return texts


async def _ensure_include_menu_visible(page, include: list[str]):
    if not include:
        return
    locator = await _menu_items_locator(page, matched_include=True)
    if await locator.count():
        return
    await expand_matching_menus(page, include)


async def _find_clickable_item(page, text: str, matched_include: bool):
    locator = await _menu_items_locator(page, matched_include)
    count = await locator.count()
    for index in range(count):
        item = locator.nth(index)
        if (await item.inner_text()).strip() == text:
            return item
    return None


async def _menu_items_locator(page, matched_include: bool):
    """按真实菜单形态选择当前应点击的叶子菜单集合。"""
    if not matched_include:
        return page.locator(".el-menu-item:visible")
    popup_items = page.locator(".el-popper:visible .el-menu-item:visible")
    if await popup_items.count():
        return popup_items
    opened_items = page.locator(".el-sub-menu.is-opened .el-menu-item:visible")
    if await opened_items.count():
        return opened_items
    return page.locator(".el-menu-item:visible")


def _route_from_url(url: str) -> str:
    if "#" in url:
        route = url.split("#", 1)[1]
        return route if route.startswith("/") else f"/{route}"
    marker = "://"
    path_start = url.find("/", url.find(marker) + len(marker)) if marker in url else 0
    route = url[path_start:] if path_start >= 0 else ""
    return route or "/"
