import unittest
from pathlib import Path

from apps.wms.login import login_with_system


class _FakeConfig:
    base_url = "http://example.com"
    login_path = "/login"
    username = "tester"
    password = "secret"
    system = "oms"
    env = "uat"


class _FakeLocator:
    def __init__(self, page, selector: str = ""):
        self.page = page
        self.selector = selector
        self.filled_value = None
        self.clicked = False

    async def count(self):
        self.page._count_calls[self.selector] = self.page._count_calls.get(self.selector, 0) + 1
        enabled_selectors = self.page.current_enabled_selectors()
        return 1 if self.selector in enabled_selectors else 0

    async def fill(self, value):
        self.filled_value = value
        self.page.filled_fields.append((self.selector, value))
        return None

    async def click(self):
        self.clicked = True
        self.page.clicked_selectors.append(self.selector)
        return None

    @property
    def first(self):
        return self


class _FakePage:
    def __init__(self, enabled_selectors: set[str] | None = None, selector_timeline: list[set[str]] | None = None):
        self.visited_url = None
        self.url = "http://example.com/login"
        self.context = _FakeContext()
        self.wait_expressions = []
        self.enabled_selectors = enabled_selectors or set()
        self.selector_timeline = selector_timeline or []
        self.timeline_index = 0
        self.seen_selectors = []
        self.actions = []
        self._count_calls: dict[str, int] = {}
        self.filled_fields: list[tuple[str, str]] = []
        self.clicked_selectors: list[str] = []

    async def goto(self, url):
        self.visited_url = url
        self.url = url
        self.actions.append(("goto", url))

    def locator(self, selector):
        self.seen_selectors.append(selector)
        return _FakeLocator(self, selector)

    def current_enabled_selectors(self) -> set[str]:
        if self.selector_timeline:
            index = min(self.timeline_index, len(self.selector_timeline) - 1)
            return self.selector_timeline[index]
        return self.enabled_selectors

    async def wait_for_function(self, expression, timeout):
        self.wait_expressions.append(expression)
        self.actions.append(("wait_for_function", expression))
        return True

    async def wait_for_selector(self, selector, timeout, state=None):
        self.wait_expressions.append(selector)
        self.actions.append(("wait_for_selector", selector))
        if selector == ".el-menu,.sidebar,.layout,.app-main":
            return True
        if selector == "input[type='text'], input[type='password'], button.el-button--primary":
            while self.timeline_index < len(self.selector_timeline):
                if self.current_enabled_selectors():
                    return True
                self.timeline_index += 1
            if self.current_enabled_selectors():
                return True
        return True

    async def wait_for_timeout(self, timeout):
        self.actions.append(("wait_for_timeout", timeout))
        if self.selector_timeline and self.timeline_index < len(self.selector_timeline) - 1:
            self.timeline_index += 1
        return None


class _FakeContext:
    def __init__(self):
        self.saved_path = None

    async def storage_state(self, path):
        self.saved_path = str(path)
        Path(path).write_text('{"cookies":[],"origins":[]}', encoding="utf-8")


class LoginTest(unittest.IsolatedAsyncioTestCase):
    async def test_login_with_system_uses_configured_login_url(self):
        page = _FakePage(
            enabled_selectors={
                "input[name='username']",
                "input[name='password']",
                "button[type='submit']",
            }
        )

        ok = await login_with_system(page, _FakeConfig(), 30000, "OMS")

        self.assertTrue(ok)
        self.assertEqual(page.visited_url, "http://example.com/login")

    async def test_login_with_system_saves_storage_state(self):
        tmp_path = Path(self.id().replace(".", "_"))
        _remove_tree(tmp_path)
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        page = _FakePage(
            enabled_selectors={
                "input[name='username']",
                "input[name='password']",
                "button[type='submit']",
            }
        )

        ok = await login_with_system(page, _FakeConfig(), 30000, "OMS", auth_dir=tmp_path)

        self.assertTrue(ok)
        self.assertEqual(page.context.saved_path, str(tmp_path / "oms_uat.json"))
        self.assertTrue((tmp_path / "oms_uat.json").exists())

    async def test_login_success_waits_for_app_shell_or_non_login_url(self):
        page = _FakePage(
            enabled_selectors={
                "input[name='username']",
                "input[name='password']",
                "button[type='submit']",
            }
        )

        await login_with_system(page, _FakeConfig(), 30000, "OMS")

        self.assertTrue(any(".el-menu" in expression for expression in page.wait_expressions))

    async def test_login_can_click_element_plus_primary_button_without_text(self):
        page = _FakePage(
            enabled_selectors={
                "input[type='text']",
                "input[type='password']",
                "button.el-button--primary",
            }
        )

        ok = await login_with_system(page, _FakeConfig(), 30000, "OMS")

        self.assertTrue(ok)
        self.assertIn("button.el-button--primary", page.seen_selectors)

    async def test_login_waits_for_delayed_form_controls_before_filling(self):
        page = _FakePage(
            selector_timeline=[
                set(),
                {
                    "input[type='text']",
                    "input[type='password']",
                    "button.el-button--primary",
                },
            ]
        )

        ok = await login_with_system(page, _FakeConfig(), 30000, "OMS")

        self.assertTrue(ok)
        self.assertIn(("input[type='text']", "tester"), page.filled_fields)
        self.assertIn(("input[type='password']", "secret"), page.filled_fields)
        self.assertIn("button.el-button--primary", page.clicked_selectors)
        self.assertIn(("wait_for_selector", "input[type='text'], input[type='password'], button.el-button--primary"), page.actions)


def _remove_tree(path: Path):
    if not path.exists():
        return
    for child in sorted(path.rglob("*"), reverse=True):
        if child.is_dir():
            child.rmdir()
        else:
            child.unlink(missing_ok=True)
    path.rmdir()
