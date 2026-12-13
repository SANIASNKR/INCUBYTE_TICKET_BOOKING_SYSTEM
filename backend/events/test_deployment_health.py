import tempfile
from pathlib import Path

from django.test import override_settings
from rest_framework.test import APITestCase


class DeploymentRoutingTests(APITestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_root_and_assets_serve_built_frontend_when_present(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dist_dir = Path(tmpdir)
            assets_dir = dist_dir / "assets"
            assets_dir.mkdir(parents=True)
            (dist_dir / "index.html").write_text("<html><body>Gather App</body></html>", encoding="utf-8")
            (assets_dir / "app.js").write_text("console.log('ok');", encoding="utf-8")

            with override_settings(FRONTEND_DIST_DIR=dist_dir):
                root_resp = self.client.get("/")
                self.assertEqual(root_resp.status_code, 200)
                self.assertIn("text/html", root_resp["Content-Type"])
                self.assertIn(b"Gather App", root_resp.content)

                asset_resp = self.client.get("/assets/app.js")
                self.assertEqual(asset_resp.status_code, 200)
                self.assertIn(b"console.log", b"".join(asset_resp.streaming_content))
