"""FastAPI backend for the portfolio, Python utility tools, and stateless JWT auth."""

import base64
import hashlib
import hmac
import json
import math
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(
    title="DevPulse Python API",
    description="前後端分離架構：FastAPI Serverless API + 靜態前端",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Configuration & Stateless HS256 JWT Helpers (No external DB or C-deps needed)
# ---------------------------------------------------------------------------

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "demo1234")
AUTH_SECRET = os.getenv("AUTH_SECRET", "devpulse-final-project-secret-key")
TOKEN_TTL_SECONDS = 60 * 60 * 2  # 2 hours


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(username: str, role: str = "admin") -> tuple[str, int]:
    """Create a standard HS256 JWT token using Python stdlib."""
    now = int(time.time())
    exp = now + TOKEN_TTL_SECONDS
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload = _b64url_encode(
        json.dumps({"sub": username, "role": role, "iat": now, "exp": exp}).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = _b64url_encode(
        hmac.new(AUTH_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    )
    return f"{header}.{payload}.{signature}", exp


def verify_access_token(token: str) -> dict:
    """Verify HS256 JWT signature and expiration."""
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = _b64url_encode(
        hmac.new(AUTH_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature")

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload") from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")

    return payload


def get_current_user(authorization: Optional[str] = Header(default=None)) -> dict:
    """FastAPI dependency to extract and verify Bearer token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="請先登入管理員帳號以取得存取權限",
        )
    token = authorization.removeprefix("Bearer ").strip()
    return verify_access_token(token)


# ---------------------------------------------------------------------------
# In-Memory Portfolio Data (Stateless Demo)
# ---------------------------------------------------------------------------

PROJECTS: list[dict] = [
    {
        "id": 1,
        "title": "DevPulse 前後端分離平台",
        "category": "Web Architecture",
        "summary": "使用 FastAPI 打造 RESTful API，搭配純淨響應式前端與無狀態 JWT 驗證，一鍵部署至 Vercel Serverless。",
        "tags": ["Python", "FastAPI", "JWT", "Vercel"],
        "link": "https://github.com",
    },
    {
        "id": 2,
        "title": "智慧文字分析與詞頻引擎",
        "category": "Python Tooling",
        "summary": "透過後端正則與統計運算，即時分析中英文文本字數、閱讀時間與高頻關鍵詞。",
        "tags": ["NLP", "Counter", "REST API"],
        "link": "#tools",
    },
    {
        "id": 3,
        "title": "資訊安全密碼熵值檢測器",
        "category": "Security",
        "summary": "計算密碼字元集與 Shannon 熵值，評估暴力破解難度並提供具體強化建議。",
        "tags": ["Security", "Entropy", "Python"],
        "link": "#tools",
    },
    {
        "id": 4,
        "title": "Hash 雜湊與 Base64 編解碼服務",
        "category": "Security",
        "summary": "使用 Python hashlib 與 base64 模組提供 SHA-256、SHA-512 與 Base64 即時轉換 API。",
        "tags": ["hashlib", "Base64", "FastAPI"],
        "link": "#tools",
    },
    {
        "id": 5,
        "title": "無狀態 JWT 身分驗證模組",
        "category": "Web Architecture",
        "summary": "不依賴外部資料庫，以 HMAC-SHA256 簽章實作 Bearer Token 權限控管與過期驗證。",
        "tags": ["JWT", "HMAC", "Auth"],
        "link": "#admin",
    },
]
_next_project_id = 6


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=80)
    category: str = Field(default="Side Project", min_length=2, max_length=40)
    summary: str = Field(..., min_length=5, max_length=300)
    tags: list[str] = Field(default_factory=list, max_length=6)
    link: str = Field(default="#projects", max_length=200)


class TextAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)


class PasswordCheckRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


class HashEncodeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    mode: str = Field(default="encode", pattern="^(encode|decode)$")


# ---------------------------------------------------------------------------
# Public API Routes
# ---------------------------------------------------------------------------


@app.get("/api/health")
def health_check() -> dict:
    """Health check endpoint to verify Python Serverless runtime."""
    return {
        "status": "ok",
        "service": "DevPulse FastAPI",
        "python_version": sys.version.split()[0],
        "timestamp": int(time.time()),
    }


@app.get("/api/projects")
def list_projects() -> dict:
    """Return portfolio projects."""
    return {"projects": PROJECTS, "count": len(PROJECTS)}


@app.post("/api/auth/login")
def login(body: LoginRequest) -> dict:
    """Authenticate admin user and issue stateless HS256 JWT."""
    user_ok = hmac.compare_digest(body.username, ADMIN_USERNAME)
    pass_ok = hmac.compare_digest(body.password, ADMIN_PASSWORD)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="帳號或密碼錯誤",
        )
    token, exp = create_access_token(body.username)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": exp,
        "user": {"username": body.username, "role": "admin"},
    }


@app.post("/api/tools/text-analyze")
def analyze_text(body: TextAnalyzeRequest) -> dict:
    """Analyze text metrics, reading time, and top keywords in Python."""
    raw = body.text.strip()
    lines = [line for line in raw.splitlines() if line.strip()]
    words = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", raw)
    english_words = re.findall(r"[A-Za-z0-9_]{2,}", raw.lower())
    top_words = [{"word": w, "count": c} for w, c in Counter(english_words).most_common(5)]

    char_count = len(raw)
    char_no_space = len(re.sub(r"\s+", "", raw))
    word_count = len(words)
    reading_seconds = max(1, math.ceil(word_count / 3.5))

    return {
        "characters": char_count,
        "characters_no_spaces": char_no_space,
        "words": word_count,
        "lines": len(lines),
        "estimated_reading_seconds": reading_seconds,
        "top_english_words": top_words,
    }


@app.post("/api/tools/password-check")
def check_password(body: PasswordCheckRequest) -> dict:
    """Evaluate password entropy and security feedback."""
    pw = body.password
    pool = 0
    has_lower = any(c.islower() for c in pw)
    has_upper = any(c.isupper() for c in pw)
    has_digit = any(c.isdigit() for c in pw)
    has_symbol = any(not c.isalnum() for c in pw)

    if has_lower:
        pool += 26
    if has_upper:
        pool += 26
    if has_digit:
        pool += 10
    if has_symbol:
        pool += 32

    entropy = round(len(pw) * math.log2(max(pool, 1)), 1)
    tips = []
    if len(pw) < 12:
        tips.append("建議長度至少 12 個字元以上")
    if not has_upper:
        tips.append("加入大寫英文字母可提升複雜度")
    if not has_digit:
        tips.append("加入數字可擴大字元空間")
    if not has_symbol:
        tips.append("加入特殊符號（如 !@#$%）可大幅提高熵值")

    if entropy >= 70 and not tips:
        level = "強 (Strong)"
    elif entropy >= 45:
        level = "中 (Moderate)"
    else:
        level = "弱 (Weak)"

    return {
        "length": len(pw),
        "entropy_bits": entropy,
        "strength": level,
        "checks": {
            "lowercase": has_lower,
            "uppercase": has_upper,
            "digits": has_digit,
            "symbols": has_symbol,
        },
        "suggestions": tips or ["密碼結構良好，具備高抗暴力破解能力！"],
    }


@app.post("/api/tools/hash-encode")
def hash_and_encode(body: HashEncodeRequest) -> dict:
    """Compute SHA-256 / SHA-512 hashes and Base64 encode/decode."""
    raw_bytes = body.text.encode("utf-8")
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    sha512_hex = hashlib.sha512(raw_bytes).hexdigest()

    if body.mode == "encode":
        b64_result = base64.b64encode(raw_bytes).decode("ascii")
    else:
        try:
            b64_result = base64.b64decode(body.text.strip(), validate=True).decode("utf-8")
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Base64 解碼失敗，請確認輸入為有效的 UTF-8 Base64 字串",
            ) from exc

    return {
        "mode": body.mode,
        "sha256": sha256_hex,
        "sha512": sha512_hex,
        "base64_result": b64_result,
    }


# ---------------------------------------------------------------------------
# Protected API Routes (Require Bearer JWT)
# ---------------------------------------------------------------------------


@app.get("/api/auth/me")
def read_current_user(user: dict = Depends(get_current_user)) -> dict:
    """Verify token validity and return current authenticated user."""
    return {
        "username": user["sub"],
        "role": user["role"],
        "expires_at": user["exp"],
    }


@app.get("/api/admin/overview")
def admin_overview(user: dict = Depends(get_current_user)) -> dict:
    """Protected admin endpoint showing runtime & architecture details."""
    return {
        "operator": user["sub"],
        "project_count": len(PROJECTS),
        "python_version": sys.version.split()[0],
        "platform": sys.platform,
        "storage_mode": "Stateless In-Memory (Vercel Serverless Ready)",
    }


@app.post("/api/projects", status_code=status.HTTP_201_CREATED)
def create_project(body: ProjectCreate, user: dict = Depends(get_current_user)) -> dict:
    """Create a new portfolio item (protected route)."""
    global _next_project_id
    item = {
        "id": _next_project_id,
        "title": body.title,
        "category": body.category,
        "summary": body.summary,
        "tags": [t.strip() for t in body.tags if t.strip()][:6],
        "link": body.link or "#projects",
        "created_by": user["sub"],
    }
    _next_project_id += 1
    PROJECTS.append(item)
    return {"project": item}


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int, user: dict = Depends(get_current_user)) -> dict:
    """Delete a portfolio item by ID (protected route)."""
    for idx, proj in enumerate(PROJECTS):
        if proj["id"] == project_id:
            removed = PROJECTS.pop(idx)
            return {"deleted": removed["id"], "operator": user["sub"]}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="找不到該作品項目")


# ---------------------------------------------------------------------------
# Local Development Static File Serving
# ---------------------------------------------------------------------------

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
if PUBLIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(PUBLIC_DIR), html=True), name="static")
