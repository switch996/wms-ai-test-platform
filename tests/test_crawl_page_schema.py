import json
from pathlib import Path
import unittest

from apps.tools.crawl_page_schema import CrawlArgs, Route, _summarize_network_evidence, crawl_routes, parse_args


class CrawlPageSchemaTest(unittest.TestCase):
    def test_parse_args_supports_design_document_options(self):
        args = parse_args(
            [
                "--system",
                "wms",
                "--url",
                "http://example.com",
                "--env",
                "uat",
                "--headed",
                "--login-path",
                "/custom-login",
                "--include",
                "入库",
                "--include",
                "库存",
                "--include-file",
                "include.txt",
                "--exclude",
                "日志",
                "--resume",
                "--out-dir",
                "tmp_schema",
            ]
        )

        self.assertEqual(args.system, "wms")
        self.assertEqual(args.url, "http://example.com")
        self.assertEqual(args.env, "uat")
        self.assertTrue(args.headed)
        self.assertEqual(args.login_path, "/custom-login")
        self.assertEqual(args.login_wait_ms, 30000)
        self.assertEqual(args.page_wait_ms, 3000)
        self.assertEqual(args.max_pages, 50)
        self.assertEqual(args.include, ["入库", "库存"])
        self.assertEqual(args.include_file, "include.txt")
        self.assertEqual(args.exclude, ["日志"])
        self.assertTrue(args.resume)
        self.assertEqual(args.out_dir, "tmp_schema")

    def test_crawl_routes_writes_schema_and_index(self):
        tmp_path = Path(self.id().replace(".", "_"))
        _remove_tree(tmp_path)
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        routes = [Route(menu_path=["仓配管理", "入库单"], route="/inbound/list", url="http://example/#/inbound/list")]

        summary = crawl_routes(
            args=CrawlArgs(system="wms", base_url="http://example", out_dir=tmp_path, resume=False),
            routes=routes,
            schema_loader=lambda route: {
                "searchForm": {
                    "fields": [
                        {"label": "入库单号", "selector": {"primary": "#receivingCode"}},
                        {"label": "客户", "selector": {"primary": "input:nth-child(2)", "fragile": True}},
                    ]
                },
                "table": {"columns": [{"title": "入库单号"}]},
                "toolbar": [{"text": "新增", "selector": {"primary": "button:has-text('新增')"}}],
                "warnings": [],
            },
        )

        files = [path.name for path in tmp_path.glob("*.json")]
        self.assertIn("_index.json", files)
        self.assertEqual(summary["succeeded"], 1)
        self.assertEqual(summary["failed"], 0)
        index = json.loads((tmp_path / "_index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["system"], "WMS")
        self.assertEqual(index["totalRoutes"], 1)
        self.assertEqual(index["routes"][0]["status"], "ok")
        self.assertEqual(index["routes"][0]["fieldCount"], 2)
        self.assertEqual(index["routes"][0]["columnCount"], 1)
        self.assertEqual(index["routes"][0]["buttonCount"], 1)
        self.assertEqual(index["routes"][0]["fragileSelectorCount"], 1)
        self.assertEqual(index["routes"][0]["selectorCount"], 3)
        self.assertAlmostEqual(index["routes"][0]["fragileRate"], 0.3333, places=4)
        self.assertRegex(index["routes"][0]["structuralHash"], r"^[0-9a-f]{40}$")

    def test_crawl_routes_resume_skips_existing_schema(self):
        tmp_path = Path(self.id().replace(".", "_"))
        _remove_tree(tmp_path)
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        route = Route(menu_path=["仓配管理", "入库单"], route="/inbound/list", url="http://example/#/inbound/list")
        existing = tmp_path / "仓配管理__入库单__inbound_list.json"
        existing.write_text("{}", encoding="utf-8")

        summary = crawl_routes(
            args=CrawlArgs(system="wms", base_url="http://example", out_dir=tmp_path, resume=True),
            routes=[route],
            schema_loader=lambda _: self.fail("resume 模式不应重复抓取已有 schema"),
        )

        self.assertEqual(summary["succeeded"], 1)
        self.assertEqual(summary["routes"][0]["status"], "skipped")

    def test_crawl_routes_retries_transient_page_failures(self):
        tmp_path = Path(self.id().replace(".", "_"))
        _remove_tree(tmp_path)
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        route = Route(menu_path=["仓配管理", "库存查询"], route="/stock/list", url="http://example/#/stock/list")
        attempts = {"count": 0}

        def loader(_: Route):
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise RuntimeError("net::ERR_CONNECTION_RESET")
            return {"searchForm": {"fields": []}, "table": {"columns": []}, "toolbar": [], "warnings": []}

        summary = crawl_routes(
            args=CrawlArgs(system="wms", base_url="http://example", out_dir=tmp_path, resume=False),
            routes=[route],
            schema_loader=loader,
            max_attempts=3,
        )

        self.assertEqual(attempts["count"], 3)
        self.assertEqual(summary["succeeded"], 1)
        self.assertEqual(summary["failed"], 0)
        self.assertEqual(summary["routes"][0]["status"], "ok")

    def test_crawl_routes_records_page_failure_and_continues(self):
        tmp_path = Path(self.id().replace(".", "_"))
        _remove_tree(tmp_path)
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        routes = [
            Route(menu_path=["仓配管理", "失败页"], route="/bad", url="http://example/#/bad"),
            Route(menu_path=["仓配管理", "成功页"], route="/ok", url="http://example/#/ok"),
        ]

        def loader(route: Route):
            if route.route == "/bad":
                raise RuntimeError("页面加载失败")
            return {"searchForm": {"fields": []}, "table": {"columns": []}, "toolbar": [], "warnings": []}

        screenshots = []

        screenshot_dir = tmp_path / "artifacts" / "run001"

        summary = crawl_routes(
            args=CrawlArgs(
                system="wms",
                base_url="http://example",
                out_dir=tmp_path,
                resume=False,
                screenshot_dir=screenshot_dir,
            ),
            routes=routes,
            schema_loader=loader,
            screenshot_saver=lambda route, path: screenshots.append((route.route, path.name)),
        )

        self.assertEqual(summary["succeeded"], 1)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual([item["status"] for item in summary["routes"]], ["error", "ok"])
        self.assertIn("页面加载失败", summary["routes"][0]["error"])
        self.assertEqual(screenshots, [("/bad", "仓配管理__失败页__bad.png")])
        self.assertEqual(
            summary["routes"][0]["screenshot"],
            str(screenshot_dir / "仓配管理__失败页__bad.png"),
        )

    def test_crawl_routes_writes_index_when_interrupted(self):
        tmp_path = Path(self.id().replace(".", "_"))
        _remove_tree(tmp_path)
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        routes = [
            Route(menu_path=["仓配管理", "成功页"], route="/ok", url="http://example/#/ok"),
            Route(menu_path=["仓配管理", "中断页"], route="/interrupt", url="http://example/#/interrupt"),
        ]

        def loader(route: Route):
            if route.route == "/interrupt":
                raise KeyboardInterrupt()
            return {"searchForm": {"fields": []}, "table": {"columns": []}, "toolbar": [], "warnings": []}

        summary = crawl_routes(
            args=CrawlArgs(system="wms", base_url="http://example", out_dir=tmp_path, resume=False),
            routes=routes,
            schema_loader=loader,
        )

        index = json.loads((tmp_path / "_index.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["succeeded"], 1)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual([item["status"] for item in index["routes"]], ["ok", "interrupted"])
        self.assertIn("用户中断", index["routes"][1]["error"])


def _remove_tree(path: Path):
    if not path.exists():
        return
    for child in sorted(path.rglob("*"), reverse=True):
        if child.is_dir():
            child.rmdir()
        else:
            child.unlink(missing_ok=True)
    path.rmdir()


class _FakeRequest:
    def __init__(self, url: str, method: str = "POST", resource_type: str = "xhr", post_data: str | None = None):
        self.url = url
        self.method = method
        self.resource_type = resource_type
        self.post_data = post_data


class _FakeResponse:
    def __init__(self, url: str, request: _FakeRequest, payload: dict, status: int = 200):
        self.url = url
        self.request = request
        self.status = status
        self.headers = {"content-type": "application/json"}
        self._payload = payload

    async def json(self):
        return self._payload


class CrawlPageSchemaNetworkEvidenceTest(unittest.IsolatedAsyncioTestCase):
    async def test_summarize_network_evidence_keeps_request_payload_for_follow_up_analysis(self):
        request = _FakeRequest(
            url="http://example.com/wms/front/shipping_method/get_list",
            post_data=json.dumps(
                {
                    "warehouseIdList": [1],
                    "logisticsBusinessType": 0,
                    "orderBusinessType": 0,
                },
                ensure_ascii=False,
            ),
        )
        response = _FakeResponse(
            url="http://example.com/wms/front/shipping_method/get_list",
            request=request,
            payload={"code": "200", "msg": "success", "data": []},
        )

        evidence = await _summarize_network_evidence([response], "example.com")

        self.assertEqual(
            evidence[0]["requestPayload"],
            {
                "warehouseIdList": [1],
                "logisticsBusinessType": 0,
                "orderBusinessType": 0,
            },
        )
