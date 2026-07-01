from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin

from apps.tools.crawl_page_schema import Route
from apps.tools.schema_extractor import HtmlNode, normalize_text


class _MenuParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = HtmlNode("document", {})
        self.current = self.root

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        node = HtmlNode(tag, {key: value or "" for key, value in attrs}, self.current)
        self.current.children.append(node)
        if tag not in {"br", "input", "img", "meta", "link"}:
            self.current = node

    def handle_endtag(self, tag: str):
        node = self.current
        while node.parent is not None:
            if node.tag == tag:
                self.current = node.parent
                return
            node = node.parent

    def handle_data(self, data: str):
        self.current.text_parts.append(data)


def discover_routes_from_html(
    html: str,
    base_url: str,
    include: list[str],
    exclude: list[str],
    max_pages: int,
) -> list[Route]:
    """从菜单 HTML 中发现可抓取页面路由。

    include/exclude 按菜单文案和路由关键字过滤，max_pages 用作安全阀。返回的
    Route 可直接交给页面 Schema 抓取编排层。
    """
    parser = _MenuParser()
    parser.feed(html)
    routes: list[Route] = []
    for node in _walk(parser.root):
        if not _is_menu_leaf(node):
            continue
        route = _route_value(node)
        text = node.text()
        if not route or not text:
            continue
        menu_path = _menu_path(node)
        haystack = " ".join([*menu_path, route])
        if include and not any(keyword in haystack for keyword in include):
            continue
        if exclude and any(keyword in haystack for keyword in exclude):
            continue
        routes.append(Route(menu_path=menu_path, route=route, url=_absolute_route_url(base_url, route)))
        if len(routes) >= max_pages:
            break
    return routes


def _walk(node: HtmlNode) -> list[HtmlNode]:
    result = []
    for child in node.children:
        result.append(child)
        result.extend(_walk(child))
    return result


def _is_menu_leaf(node: HtmlNode) -> bool:
    classes = node.attrs.get("class", "").split()
    return node.tag == "a" or "el-menu-item" in classes or bool(_route_value(node))


def _route_value(node: HtmlNode) -> str:
    raw = node.attrs.get("data-route") or node.attrs.get("index") or node.attrs.get("href") or ""
    if raw.startswith("#"):
        raw = raw[1:]
    if not raw.startswith("/"):
        raw = f"/{raw}" if raw else ""
    return raw


def _menu_path(node: HtmlNode) -> list[str]:
    labels = [node.text()]
    current = node.parent
    while current is not None and current.tag != "document":
        if "el-sub-menu" in current.attrs.get("class", "").split():
            title = _first_direct_text(current)
            if title:
                labels.append(title)
        current = current.parent
    return list(reversed([label for label in labels if label]))


def _first_direct_text(node: HtmlNode) -> str:
    for child in node.children:
        if child.tag in {"span", "div"} and child.text():
            return child.text()
    return normalize_text("".join(node.text_parts))


def _absolute_route_url(base_url: str, route: str) -> str:
    base = base_url.rstrip("/")
    if route.startswith("http://") or route.startswith("https://"):
        return route
    return urljoin(f"{base}/", f"#{route}")
