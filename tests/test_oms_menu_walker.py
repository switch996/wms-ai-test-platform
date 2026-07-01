import unittest

from apps.oms.menu_walker import discover_routes


class OmsMenuWalkerSessionTest(unittest.IsolatedAsyncioTestCase):
    async def test_discover_routes_reads_oms_session_menu_tree(self):
        page = _OmsSessionMenuPage()

        routes = await discover_routes(page, include=[], exclude=[], max_pages=10, base_url="http://oms.example.com")

        self.assertEqual(
            [route.route for route in routes],
            [
                "/product/product/list",
                "/product/product/create",
                "/platform/platform-product-mapping/list",
                "/receiving/receiving/index",
            ],
        )
        self.assertEqual(
            [route.url for route in routes],
            [
                "http://oms.example.com/product/product/list",
                "http://oms.example.com/product/product/create",
                "http://oms.example.com/platform/platform-product-mapping/list",
                "http://oms.example.com/receiving/receiving/index",
            ],
        )
        self.assertEqual(page.expand_clicks, 0)


class _OmsSessionMenuPage:
    def __init__(self):
        self.url = "http://oms.example.com/home"
        self.expand_clicks = 0

    async def wait_for_selector(self, selector: str, timeout: int, state=None):
        return None

    def locator(self, selector: str):
        return _OmsSessionMenuLocator(self)

    async def wait_for_timeout(self, timeout: int):
        return None

    async def content(self):
        return '<ul class="el-menu"></ul>'

    async def evaluate(self, script: str, arg=None):
        if "localStorage.getItem('OMS_SESSION')" in script:
            return {
                "userToken": "token",
                "menuList": [
                    {
                        "name": "商品管理",
                        "children": [
                            {
                                "name": "商品管理",
                                "children": [
                                    {"name": "商品列表", "path": "/product/product/list"},
                                    {"name": "新增商品", "path": "/product/product/create"},
                                ],
                            },
                            {
                                "name": "商品映射",
                                "children": [
                                    {"name": "平台商品映射", "path": "/platform/platform-product-mapping/list"},
                                ],
                            },
                        ],
                    },
                    {
                        "name": "仓配管理",
                        "children": [
                            {
                                "name": "入库管理",
                                "children": [
                                    {"name": "入库单列表", "path": "/receiving/receiving/index"},
                                ],
                            }
                        ],
                    },
                ],
            }
        return None


class _OmsSessionMenuLocator:
    def __init__(self, page):
        self.page = page

    async def count(self):
        return 0

    def nth(self, index: int):
        return self

    @property
    def first(self):
        return self

    async def click(self, timeout=None):
        self.page.expand_clicks += 1
