from pathlib import Path
import unittest


from core.config import load_env


class ConfigTest(unittest.TestCase):
    def test_load_env_reads_system_env_and_cli_overrides(self):
        tmp_path = Path(self.id().replace(".", "_"))
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        env_file = tmp_path / ".env"
        env_file.write_text(
            "\n".join(
                [
                    "AI_TEST_ENV=uat",
                    "WMS_UAT_BASE_URL=http://uat.wms.example.com",
                    "WMS_UAT_USERNAME=wms-user",
                    "WMS_UAT_PASSWORD=wms-pass",
                    "WMS_UAT_LOGIN_PATH=/login",
                    "WMS_UAT_HEADLESS=false",
                    "AI_TEST_UAT_TIMEOUT_MS=45000",
                ]
            ),
            encoding="utf-8",
        )

        config = load_env(
            system="wms",
            env=None,
            env_file=env_file,
            url_override="http://override.example.com",
            login_path_override="/custom-login",
            headed=True,
        )

        self.assertEqual(config.system, "wms")
        self.assertEqual(config.env, "uat")
        self.assertEqual(config.base_url, "http://override.example.com")
        self.assertEqual(config.username, "wms-user")
        self.assertEqual(config.password, "wms-pass")
        self.assertEqual(config.login_path, "/custom-login")
        self.assertFalse(config.headless)
        self.assertEqual(config.timeout_ms, 45000)

    def test_load_env_requires_base_url(self):
        tmp_path = Path(self.id().replace(".", "_"))
        tmp_path.mkdir(exist_ok=True)
        self.addCleanup(lambda: _remove_tree(tmp_path))
        env_file = tmp_path / ".env"
        env_file.write_text("AI_TEST_ENV=uat\nWMS_UAT_USERNAME=user", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "WMS_UAT_BASE_URL"):
            load_env(system="wms", env=None, env_file=env_file)


def _remove_tree(path: Path):
    for child in path.iterdir():
        child.unlink()
    path.rmdir()
