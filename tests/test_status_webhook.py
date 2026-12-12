import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError


class StatusWebhookTests(unittest.TestCase):
    def _module(self):
        self.assertIsNotNone(importlib.util.find_spec("utils.status_webhook"))
        from utils import status_webhook
        return status_webhook

    def test_accepts_only_discord_incoming_webhook_urls(self):
        module = self._module()
        good = "https://discord.com/api/webhooks/123456789/secret-token"
        self.assertEqual(module.validate_webhook_url(good), good)
        for bad in (
            "http://discord.com/api/webhooks/123/token",
            "https://example.com/api/webhooks/123/token",
            "https://discord.com.evil.test/api/webhooks/123/token",
            "https://discord.com/api/webhooks/123/token?thread_id=1",
            "https://discord.com:invalid/api/webhooks/123/token",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(module.WebhookError):
                    module.validate_webhook_url(bad)

    def test_startup_and_deploy_messages_use_sha_without_mentions(self):
        module = self._module()
        image = "ghcr.io/themilitaryhub/rentron:sha-" + "a" * 40
        for event in ("startup", "deploy"):
            with self.subTest(event=event):
                payload = module.build_payload(event, image)
                self.assertIn("aaaaaaa", payload["content"])
                self.assertEqual(payload["allowed_mentions"], {"parse": []})
                self.assertNotIn("@everyone", payload["content"])

    def test_startup_uses_latest_version_and_notes_for_each_environment(self):
        module = self._module()
        changelog = (
            "# Changelog\n\n## [Unreleased]\n\n- Work in progress\n\n"
            "## [1.2.3] - 2026-12-11\n\n- New status alerts\n\n"
            "## [1.2.2] - 2026-12-10\n\n- Older release\n"
        )
        sha = "a" * 40
        path = Mock(spec=Path)
        path.read_text.return_value = changelog
        with patch.object(module, "CHANGELOG_PATH", path, create=True):
            for tag, version in (("sha-", "v1.2.3"), ("dev-sha-", "v1.2.3-dev")):
                with self.subTest(tag=tag):
                    content = module.build_payload("startup", f"rentron:{tag}{sha}")["content"]
                    self.assertIn(f"`{version}`", content)
                    self.assertIn("New status alerts", content)
                    self.assertIn(f"/blob/{sha}/CHANGELOG.md", content)
                    self.assertNotIn("Work in progress", content)
                    self.assertNotIn("Older release", content)

    def test_missing_changelog_preserves_startup_alert(self):
        module = self._module()
        path = Mock(spec=Path)
        path.read_text.side_effect = FileNotFoundError
        with patch.object(module, "CHANGELOG_PATH", path, create=True):
            payload = module.build_payload("startup", "rentron:dev-sha-" + "b" * 40)
        self.assertIn("bbbbbbbbbbbb", payload["content"])
        self.assertIn("Bot started and ready", payload["content"])

    def test_long_release_notes_fit_discord_and_keep_changelog_link(self):
        module = self._module()
        sha = "c" * 40
        path = Mock(spec=Path)
        path.read_text.return_value = "## [1.0.0] - 2026-12-11\n\n- " + "🚀" * 2000
        with patch.object(module, "CHANGELOG_PATH", path, create=True):
            content = module.build_payload("startup", f"rentron:sha-{sha}")["content"]
        self.assertIn("🚀", content)
        self.assertLessEqual(len(content.encode("utf-16-le")) // 2, 2000)
        self.assertIn(f"/blob/{sha}/CHANGELOG.md", content)

    def test_http_error_does_not_expose_webhook_token(self):
        module = self._module()
        url = "https://discord.com/api/webhooks/123456789/secret-token"
        error = HTTPError(url, 404, "Not Found", {}, None)
        with patch("utils.status_webhook.urlopen", side_effect=error):
            with self.assertRaises(module.WebhookError) as caught:
                module.send_status_webhook(url, "deploy", "rentron:sha-" + "b" * 40)
        self.assertNotIn("secret-token", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
