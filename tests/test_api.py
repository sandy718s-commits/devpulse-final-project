"""Automated unit and E2E tests for the DevPulse FastAPI application."""

import json
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request

from api.index import (
    HashEncodeRequest,
    PasswordCheckRequest,
    TextAnalyzeRequest,
    analyze_text,
    check_password,
    create_access_token,
    hash_and_encode,
    verify_access_token,
)
from fastapi import HTTPException


class TestCoreLogic(unittest.TestCase):
    """Unit tests for JWT helpers and Python utility endpoints."""

    def test_jwt_roundtrip_and_tamper_rejection(self) -> None:
        token, exp = create_access_token("admin", "admin")
        self.assertGreater(exp, int(time.time()))
        payload = verify_access_token(token)
        self.assertEqual(payload["sub"], "admin")

        tampered = token[:-4] + "xxxx"
        with self.assertRaises(HTTPException) as ctx:
            verify_access_token(tampered)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_text_analyzer(self) -> None:
        res = analyze_text(TextAnalyzeRequest(text="Python FastAPI\nPython Vercel"))
        self.assertEqual(res["words"], 4)
        self.assertEqual(res["lines"], 2)
        self.assertEqual(res["top_english_words"][0], {"word": "python", "count": 2})

    def test_password_checker(self) -> None:
        weak = check_password(PasswordCheckRequest(password="1234"))
        strong = check_password(PasswordCheckRequest(password="SuperSecure@2026!"))
        self.assertIn("弱", weak["strength"])
        self.assertIn("強", strong["strength"])

    def test_hash_and_base64(self) -> None:
        encoded = hash_and_encode(HashEncodeRequest(text="DevPulse", mode="encode"))
        self.assertEqual(encoded["base64_result"], "RGV2UHVsc2U=")
        decoded = hash_and_encode(HashEncodeRequest(text="RGV2UHVsc2U=", mode="decode"))
        self.assertEqual(decoded["base64_result"], "DevPulse")

        with self.assertRaises(HTTPException) as ctx:
            hash_and_encode(HashEncodeRequest(text="!!!not_base64!!!", mode="decode"))
        self.assertEqual(ctx.exception.status_code, 400)


class TestLiveServerE2E(unittest.TestCase):
    """End-to-end HTTP tests against a live Uvicorn instance."""

    proc: subprocess.Popen
    base_url = "http://127.0.0.1:8766"

    @classmethod
    def setUpClass(cls) -> None:
        cls.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "api.index:app", "--host", "127.0.0.1", "--port", "8766"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        for _ in range(30):
            try:
                with urllib.request.urlopen(cls.base_url + "/api/health", timeout=1) as r:
                    if r.status == 200:
                        return
            except Exception:
                time.sleep(0.2)
        raise RuntimeError("Uvicorn server failed to start for E2E tests")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.proc.terminate()
        cls.proc.wait(timeout=5)

    def _req(self, path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method)
        with urllib.request.urlopen(request) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_frontend_and_auth_crud_flow(self) -> None:
        with urllib.request.urlopen(self.base_url + "/") as r:
            html = r.read().decode("utf-8")
            self.assertIn("DevPulse", html)

        status_code, projects = self._req("/api/projects")
        self.assertEqual(status_code, 200)
        self.assertGreaterEqual(projects["count"], 5)

        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._req("/api/projects", "POST", {"title": "Unauth", "summary": "Should fail"})
        self.assertEqual(ctx.exception.code, 401)

        _, auth = self._req("/api/auth/login", "POST", {"username": "admin", "password": "demo1234"})
        token = auth["access_token"]

        status_code, created = self._req(
            "/api/projects",
            "POST",
            {"title": "E2E Project", "category": "Testing", "summary": "Created in test", "tags": ["Test"]},
            token=token,
        )
        self.assertEqual(status_code, 201)
        new_id = created["project"]["id"]

        status_code, deleted = self._req(f"/api/projects/{new_id}", "DELETE", token=token)
        self.assertEqual(status_code, 200)
        self.assertEqual(deleted["deleted"], new_id)


if __name__ == "__main__":
    unittest.main()
