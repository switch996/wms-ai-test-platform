from pathlib import Path
import unittest

from core.browser import build_context_options


class BrowserTest(unittest.TestCase):
    def test_build_context_options_uses_existing_storage_state(self):
        tmp_path = Path(self.id().replace(".", "_"))
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        storage_state = tmp_path / "wms_uat.json"
        storage_state.write_text('{"cookies":[],"origins":[]}', encoding="utf-8")

        options = build_context_options(storage_state)

        self.assertEqual(options, {"storage_state": str(storage_state)})

    def test_build_context_options_ignores_missing_storage_state(self):
        options = build_context_options(Path("missing_auth_state.json"))

        self.assertEqual(options, {})


def _remove_tree(path: Path):
    for child in path.glob("*"):
        child.unlink()
    path.rmdir()
