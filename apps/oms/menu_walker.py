import json
from urllib.parse import urljoin

from apps.tools.crawl_page_schema import Route
from apps.tools.menu_parser import discover_routes_from_html
from apps.wms.menu_walker import expand_lazy_menus
from core.logging import get_logger


log = get_logger(__name__)


async def discover_routes(page, include: list[str], exclude: list[str], max_pages: int, base_url: str):
    """发现 OMS 当前账号可访问的菜单叶子路由。"""
    await page.wait_for_selector(".el-menu", timeout=30000)

    routes = await discover_routes_by_session_menu(page, include, exclude, max_pages, base_url)
    if routes:
        return routes

    await expand_lazy_menus(page)
    html = await page.content()
    return discover_routes_from_html(html, base_url, include, exclude, max_pages)


async def discover_routes_by_session_menu(
    page,
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
) -> list[Route]:
    """优先从 OMS 前端会话缓存的 menuList 读取完整菜单。"""
    if not hasattr(page, "evaluate"):
        return []
    try:
        payload = await page.evaluate(
            """
            () => {
              const raw = localStorage.getItem('OMS_SESSION');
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
        log.error("读取本地会话菜单失败, storageKey:OMS_SESSION, err:%s", exc, exc_info=True)
        return []

    routes = _routes_from_session_payload(payload, include, exclude, max_pages, base_url)
    if routes:
        log.info("本地会话发现路由完成, storageKey:OMS_SESSION, routeCount:%d", len(routes))
    return routes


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
    routes: list[Route] = []
    seen_routes: set[str] = set()
    _append_routes_from_nodes(payload.get("menuList") or [], [], include, exclude, max_pages, base_url, routes, seen_routes)
    return routes


def _append_routes_from_nodes(
    nodes: list[dict],
    parents: list[str],
    include: list[str],
    exclude: list[str],
    max_pages: int,
    base_url: str,
    routes: list[Route],
    seen_routes: set[str],
):
    for node in nodes:
        if len(routes) >= max_pages:
            return
        text = _menu_name(node)
        next_parents = [*parents, text] if text else parents
        children = node.get("children") or []
        route = str(node.get("path") or "").strip()
        if route and route != "/" and not children:
            if not route.startswith("/"):
                route = f"/{route.lstrip('/')}"
            haystack = " ".join([*next_parents, route])
            if include and not any(keyword in haystack for keyword in include):
                continue
            if exclude and any(keyword in haystack for keyword in exclude):
                continue
            if route in seen_routes:
                continue
            seen_routes.add(route)
            routes.append(
                Route(
                    menu_path=next_parents or [route],
                    route=route,
                    url=_absolute_route_url(base_url, route),
                )
            )
            continue
        if children:
            _append_routes_from_nodes(children, next_parents, include, exclude, max_pages, base_url, routes, seen_routes)


def _menu_name(item: dict) -> str:
    return str(item.get("name") or item.get("nameEn") or "").strip()


def _absolute_route_url(base_url: str, route: str) -> str:
    base = base_url.rstrip("/")
    return urljoin(f"{base}/", route.lstrip("/"))
