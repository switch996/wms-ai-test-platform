import unittest

from apps.oms.menu_walker import discover_routes_from_html as discover_oms_routes_from_html
from apps.wms.menu_walker import discover_routes, discover_routes_from_html as discover_wms_routes_from_html


class MenuWalkerTest(unittest.IsolatedAsyncioTestCase):
    def test_wms_discovers_leaf_routes_with_filters_and_limit(self):
        html = """
        <ul class="el-menu">
          <li class="el-sub-menu">
            <span>仓配管理</span>
            <ul>
              <li class="el-menu-item" data-route="/inbound/list">入库单列表</li>
              <li class="el-menu-item" data-route="/stock/list">库存查询</li>
              <li class="el-menu-item" data-route="/system/log">系统日志</li>
            </ul>
          </li>
        </ul>
        """

        routes = discover_wms_routes_from_html(
            html,
            base_url="http://wms.example.com",
            include=["列表", "查询"],
            exclude=["日志"],
            max_pages=1,
        )

        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].menu_path, ["仓配管理", "入库单列表"])
        self.assertEqual(routes[0].route, "/inbound/list")
        self.assertEqual(routes[0].url, "http://wms.example.com/#/inbound/list")

    def test_oms_discovers_anchor_href_routes(self):
        html = """
        <ul class="el-menu">
          <li class="el-sub-menu">
            <span>订单管理</span>
            <a class="el-menu-item" href="#/order/list">订单列表</a>
          </li>
        </ul>
        """

        routes = discover_oms_routes_from_html(html, base_url="http://oms.example.com", include=[], exclude=[], max_pages=10)

        self.assertEqual(routes[0].menu_path, ["订单管理", "订单列表"])
        self.assertEqual(routes[0].route, "/order/list")
        self.assertEqual(routes[0].url, "http://oms.example.com/#/order/list")

    async def test_discover_routes_reads_wms_nav_menu_api_before_click_fallback(self):
        page = _NavMenuApiPage()

        routes = await discover_routes(page, include=["库存"], exclude=[], max_pages=10, base_url="http://wms.example.com")

        self.assertEqual(
            [route.route for route in routes],
            [
                "/warehouse/take-stock/list",
                "/warehouse/inventory/stockOverviewListTOC",
            ],
        )
        self.assertEqual(page.menu_clicks, 0)

    async def test_discover_routes_reads_wms_session_menu_list_before_fetch_fallback(self):
        page = _SessionMenuPage()

        routes = await discover_routes(page, include=[], exclude=[], max_pages=10, base_url="http://wms.example.com")

        self.assertEqual(
            [route.route for route in routes],
            [
                "/warehouse/container/list",
                "/warehouse/container-operation/list",
            ],
        )
        self.assertEqual(page.menu_clicks, 0)

    async def test_discover_routes_expands_lazy_sub_menus(self):
        page = _FakePage(
            before_html='<ul class="el-menu"><li class="el-sub-menu"><span>仓配管理</span></li></ul>',
            after_html="""
            <ul class="el-menu">
              <li class="el-sub-menu is-opened">
                <span>仓配管理</span>
                <ul><li class="el-menu-item" data-route="/stock/list">库存查询</li></ul>
              </li>
            </ul>
            """,
        )

        routes = await discover_routes(page, include=[], exclude=[], max_pages=10, base_url="http://wms.example.com")

        self.assertEqual(page.expand_clicks, 1)
        self.assertEqual(routes[0].route, "/stock/list")

    async def test_discover_routes_falls_back_to_clicking_menu_items_without_route_attrs(self):
        page = _ClickFallbackPage(
            html="""
            <ul class="el-menu">
              <li class="el-sub-menu"><span>库存</span></li>
              <li class="el-menu-item">库存查询</li>
            </ul>
            """,
            route_url="http://wms.example.com/#/inventory/list",
        )

        routes = await discover_routes(page, include=["库存"], exclude=[], max_pages=5, base_url="http://wms.example.com")

        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].menu_path, ["库存查询"])
        self.assertEqual(routes[0].route, "/inventory/list")
        self.assertEqual(page.menu_clicks, 1)

    async def test_discover_routes_does_not_expand_other_groups_after_include_match(self):
        page = _KeywordMatchPage()

        routes = await discover_routes(page, include=["库存"], exclude=[], max_pages=5, base_url="http://wms.example.com")

        self.assertEqual(page.keyword_expand_clicks, 1)
        self.assertEqual(page.generic_expand_clicks, 0)
        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].route, "/inventory/list")

    async def test_discover_routes_with_include_group_keeps_menu_expanded_and_collects_all_visible_children(self):
        page = _InventoryIncludePage()

        routes = await discover_routes(page, include=["库存"], exclude=[], max_pages=5, base_url="http://wms.example.com")

        self.assertEqual(page.keyword_expand_clicks, 1)
        self.assertEqual(page.generic_expand_clicks, 0)
        self.assertEqual(
            [route.route for route in routes],
            [
                "/warehouse/take-stock/list",
                "/warehouse/inventory/stockOverviewListTOC",
                "/warehouse/inventory/stockOverviewListTOB",
            ],
        )
        self.assertEqual(
            [route.menu_path for route in routes],
            [["盘点单列表"], ["TOC库存"], ["TOB库存"]],
        )

    async def test_discover_routes_with_include_group_reads_popup_menu_items(self):
        page = _InventoryPopupPage()

        routes = await discover_routes(page, include=["库存"], exclude=[], max_pages=5, base_url="http://wms.example.com")

        self.assertEqual(page.keyword_expand_clicks, 1)
        self.assertEqual(
            [route.route for route in routes],
            [
                "/warehouse/take-stock/list",
                "/warehouse/inventory/stockOverviewListTOC",
                "/warehouse/inventory/stockOverviewListTOB",
            ],
        )

    async def test_discover_routes_reopens_popup_menu_after_each_navigation(self):
        page = _InventoryPopupNavigationPage()

        routes = await discover_routes(page, include=["库存"], exclude=[], max_pages=5, base_url="http://wms.example.com")

        self.assertEqual(page.keyword_expand_clicks, 3)
        self.assertEqual(
            [route.route for route in routes],
            [
                "/warehouse/take-stock/list",
                "/warehouse/inventory/stockOverviewListTOC",
                "/warehouse/inventory/stockOverviewListTOB",
            ],
        )


class _FakeLocator:
    def __init__(self, page, selector: str):
        self.page = page
        self.selector = selector

    async def count(self):
        if self.selector in {
            ".el-sub-menu:not(.is-opened)",
            ".el-sub-menu:not(.is-opened):visible",
            ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible",
        }:
            return 1 if self.page.expand_clicks == 0 else 0
        return 1

    def nth(self, index: int):
        return self

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        self.page.expand_clicks += 1


class _FakePage:
    def __init__(self, before_html: str, after_html: str):
        self.before_html = before_html
        self.after_html = after_html
        self.expand_clicks = 0

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _FakeLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return self.after_html if self.expand_clicks else self.before_html


class _MenuItemsEmptyLocator:
    def __init__(self, page, selector: str):
        self.page = page
        self.selector = selector

    async def count(self):
        if self.selector == ".el-menu":
            return 1
        return 0

    def nth(self, index: int):
        return self

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        self.page.menu_clicks += 1

    async def inner_text(self):
        return ""


class _NavMenuApiPage:
    def __init__(self):
        self.url = "http://wms.example.com/home"
        self.menu_clicks = 0

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _MenuItemsEmptyLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return '<ul class="el-menu"></ul>'

    async def evaluate(self, script: str, keyword=None):
        if keyword == "/wms/manage/user_menu/get_nav_menu_two_levels" or "get_nav_menu_two_levels" in script:
            return {
                "data": [
                    {
                        "name": "库存",
                        "children": [
                            {"name": "盘点单列表", "path": "/warehouse/take-stock/list"},
                            {"name": "TOC库存", "path": "/warehouse/inventory/stockOverviewListTOC"},
                        ],
                    },
                    {
                        "name": "订单",
                        "children": [
                            {"name": "订单查询", "path": "/order/orders/list"},
                        ],
                    },
                ]
            }
        return 0


class _SessionMenuPage:
    def __init__(self):
        self.url = "http://wms.example.com/home"
        self.menu_clicks = 0

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _MenuItemsEmptyLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return '<ul class="el-menu"></ul>'

    async def evaluate(self, script: str, keyword=None):
        if "localStorage.getItem('WMS_SESSION')" in script:
            return {
                "userToken": "token",
                "menuList": [
                    {
                        "name": "包材与耗材",
                        "children": [
                            {"name": "容器管理", "path": "/warehouse/container/list"},
                            {"name": "容器作业管理", "path": "/warehouse/container-operation/list"},
                        ],
                    }
                ],
            }
        return {"msg": "令牌不能为空", "code": "401"}


class _ClickFallbackLocator:
    def __init__(self, page, selector: str):
        self.page = page
        self.selector = selector

    async def count(self):
        if self.selector == ".el-menu":
            return 1
        if self.selector in {
            ".el-sub-menu:not(.is-opened):visible",
            ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible",
        }:
            return 0
        if self.selector == ".el-menu-item:visible":
            return 1
        return 0

    def nth(self, index: int):
        return self

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        self.page.menu_clicks += 1
        self.page.url = self.page.route_url

    async def inner_text(self):
        return "库存查询"


class _ClickFallbackPage:
    def __init__(self, html: str, route_url: str):
        self.html = html
        self.url = "http://wms.example.com/home"
        self.route_url = route_url
        self.menu_clicks = 0

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _ClickFallbackLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return self.html


class _KeywordElement:
    def __init__(self, page):
        self.page = page

    async def click(self, timeout=None):
        self.page.keyword_expand_clicks += 1


class _KeywordHandle:
    def __init__(self, page):
        self.page = page

    def as_element(self):
        return _KeywordElement(self.page)


class _KeywordLocator:
    def __init__(self, page, selector: str):
        self.page = page
        self.selector = selector

    async def count(self):
        if self.selector == ".el-menu":
            return 1
        if self.selector == ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible":
            return 1 if self.page.keyword_expand_clicks == 0 else 0
        if self.selector in {".el-menu-item:visible", ".el-sub-menu.is-opened .el-menu-item:visible"}:
            return 1
        return 0

    def nth(self, index: int):
        return self

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        if self.selector == ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible":
            self.page.generic_expand_clicks += 1
        else:
            self.page.url = self.page.route_url

    async def inner_text(self):
        return "库存查询"


class _KeywordMatchPage:
    def __init__(self):
        self.url = "http://wms.example.com/home"
        self.route_url = "http://wms.example.com/#/inventory/list"
        self.keyword_expand_clicks = 0
        self.generic_expand_clicks = 0

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _KeywordLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return """
        <ul class="el-menu">
          <li class="el-menu-item">库存查询</li>
        </ul>
        """

    async def evaluate(self, script: str, keyword=None):
        return 1 if keyword == "库存" else 0

    async def evaluate_handle(self, script: str, keyword: str):
        return _KeywordHandle(self)


class _InventoryLeafLocator:
    def __init__(self, page, selector: str, index: int | None = None):
        self.page = page
        self.selector = selector
        self.index = index

    async def count(self):
        if self.selector == ".el-menu":
            return 1
        if self.selector == ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible":
            return 1 if self.page.keyword_expand_clicks == 0 else 0
        if self.selector in {".el-menu-item:visible", ".el-sub-menu.is-opened .el-menu-item:visible"}:
            return len(self.page.items) if self.page.menu_opened else 0
        return 0

    def nth(self, index: int):
        return _InventoryLeafLocator(self.page, self.selector, index)

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        if self.selector == ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible":
            self.page.generic_expand_clicks += 1
            return
        if self.selector in {".el-menu-item:visible", ".el-sub-menu.is-opened .el-menu-item:visible"} and self.index is not None:
            self.page.url = self.page.items[self.index][1]

    async def inner_text(self):
        if self.index is None:
            return ""
        return self.page.items[self.index][0]


class _InventoryElement:
    def __init__(self, page):
        self.page = page

    async def click(self, timeout=None):
        self.page.keyword_expand_clicks += 1


class _InventoryHandle:
    def __init__(self, page):
        self.page = page

    def as_element(self):
        if self.page is None:
            return None
        return _InventoryElement(self.page)


class _InventoryIncludePage:
    def __init__(self):
        self.url = "http://wms.example.com/home"
        self.keyword_expand_clicks = 0
        self.generic_expand_clicks = 0
        self.items = [
            ("盘点单列表", "http://wms.example.com/warehouse/take-stock/list"),
            ("TOC库存", "http://wms.example.com/warehouse/inventory/stockOverviewListTOC"),
            ("TOB库存", "http://wms.example.com/warehouse/inventory/stockOverviewListTOB"),
        ]

    @property
    def menu_opened(self) -> bool:
        return self.keyword_expand_clicks % 2 == 1

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _InventoryLeafLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return """
        <ul class="el-menu">
          <li class="el-sub-menu is-opened">
            <span>库存</span>
            <ul>
              <li class="el-menu-item">盘点单列表</li>
              <li class="el-menu-item">TOC库存</li>
              <li class="el-menu-item">TOB库存</li>
            </ul>
          </li>
        </ul>
        """

    async def evaluate(self, script: str, keyword=None):
        return 1 if keyword == "库存" else 0

    async def evaluate_handle(self, script: str, keyword: str):
        if keyword != "库存":
            return _InventoryHandle(None)
        return _InventoryHandle(self)


class _InventoryPopupLocator:
    def __init__(self, page, selector: str, index: int | None = None):
        self.page = page
        self.selector = selector
        self.index = index

    async def count(self):
        if self.selector == ".el-menu":
            return 1
        if self.selector == ".el-sub-menu[aria-expanded='false'] > .el-sub-menu__title:visible":
            return 1 if self.page.keyword_expand_clicks == 0 else 0
        if self.selector == ".el-popper:visible .el-menu-item:visible":
            return len(self.page.items) if self.page.popup_visible else 0
        if self.selector == ".el-sub-menu.is-opened .el-menu-item:visible":
            return 0
        if self.selector == ".el-menu-item:visible":
            return len(self.page.items) if self.page.popup_visible else 0
        return 0

    def nth(self, index: int):
        return _InventoryPopupLocator(self.page, self.selector, index)

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        if self.selector in {".el-popper:visible .el-menu-item:visible", ".el-menu-item:visible"} and self.index is not None:
            self.page.url = self.page.items[self.index][1]
            if hasattr(self.page, "_popup_visible"):
                self.page._popup_visible = False

    async def inner_text(self):
        if self.index is None:
            return ""
        return self.page.items[self.index][0]


class _InventoryPopupPage:
    def __init__(self):
        self.url = "http://wms.example.com/home"
        self.keyword_expand_clicks = 0
        self.generic_expand_clicks = 0
        self.items = [
            ("盘点单列表", "http://wms.example.com/warehouse/take-stock/list"),
            ("TOC库存", "http://wms.example.com/warehouse/inventory/stockOverviewListTOC"),
            ("TOB库存", "http://wms.example.com/warehouse/inventory/stockOverviewListTOB"),
        ]

    @property
    def popup_visible(self) -> bool:
        return self.keyword_expand_clicks == 1

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _InventoryPopupLocator(self, selector)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return """
        <ul class="el-menu">
          <li class="el-sub-menu">
            <span>库存</span>
          </li>
        </ul>
        """

    async def evaluate(self, script: str, keyword=None):
        return 1 if keyword == "库存" else 0

    async def evaluate_handle(self, script: str, keyword: str):
        if keyword != "库存":
            return _InventoryHandle(None)
        return _InventoryHandle(self)


class _InventoryPopupNavigationPage(_InventoryPopupPage):
    def __init__(self):
        super().__init__()
        self._popup_visible = False

    @property
    def popup_visible(self) -> bool:
        return self._popup_visible

    async def evaluate_handle(self, script: str, keyword: str):
        if keyword != "库存":
            return _InventoryPopupNavigationHandle(None)
        return _InventoryPopupNavigationHandle(self)


class _InventoryPopupNavigationElement:
    def __init__(self, page):
        self.page = page

    async def click(self, timeout=None):
        self.page.keyword_expand_clicks += 1
        self.page._popup_visible = True


class _InventoryPopupNavigationHandle:
    def __init__(self, page):
        self.page = page

    def as_element(self):
        if self.page is None:
            return None
        return _InventoryPopupNavigationElement(self.page)
