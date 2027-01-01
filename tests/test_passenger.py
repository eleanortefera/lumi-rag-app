"""The cPanel entry point has to serve the page and the API together."""

from pathlib import Path

import httpx
import pytest

DIST = Path(__file__).parent.parent / "dist"


@pytest.mark.skipif(not (DIST / "index.html").exists(), reason="the page is not built")
def test_serves_page_and_api() -> None:
    from passenger_wsgi import application

    with httpx.Client(transport=httpx.WSGITransport(app=application), base_url="http://lumi.test") as client:
        page = client.get("/")
        assert page.status_code == 200
        assert '<div id="root">' in page.text
        assert "default-src 'self'" in page.headers["content-security-policy"]
        assert client.get("/passenger_wsgi.py").status_code == 404
        assert client.post("/api/review", json={"step": 0, "was_right": True}).status_code == 200
