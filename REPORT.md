# 期末專題報告：DevPulse 前後端分離個人網站與 Python 雲端工具平台

## 1. 專題動機與目標
本專題旨在建立一個結合**個人作品集展示**、**Python 線上工具服務**與**會員權限控管**的現代化網站，並以 **GitHub 版控**搭配 **Vercel Serverless** 完成自動化雲端部署。

考量傳統教學專案常將前後端程式碼混雜在同一模板中，本專題特別採用**前後端分離架構**：
- 前端專注於使用者介面與互動體驗（HTML5 / CSS3 / Vanilla JavaScript）。
- 後端以 Python FastAPI 提供標準化 RESTful API，並透過 OpenAPI (`/docs`) 自動生成互動式文件。

---

## 2. 系統架構設計

```mermaid
flowchart LR
    U["使用者瀏覽器"] -->|"靜態資源 / (HTML, CSS, JS)"| CDN["Vercel Static CDN (public/)"]
    U -->|"RESTful API /api/*"| RW["vercel.json Rewrites"]
    RW -->|"ASGI Serverless"| API["Python FastAPI (api/index.py)"]
    API -->|"公開查詢"| P["作品集資料 / Python 工具運算"]
    API -->|"Bearer HS256 JWT 驗證"| A["管理員控制台 (CRUD)"]
```

### 關鍵架構決策
1. **為何選擇 FastAPI + 靜態前端？**
   - Vercel 對 Python 提供 Serverless Function 支援；將前端置於 `public/` 可由 CDN 直接快取加速，後端集中於 `api/index.py` 則能縮短冷啟動時間並避免 CORS 跨網域問題。
2. **無資料庫下的權限控管（Stateless HS256 JWT）**
   - Serverless 環境無法持久化寫入本地 SQLite。本專題使用 Python 內建 `hmac`、`hashlib` 與 `base64` 實作標準 **HS256 JWT (JSON Web Token)**，搭配環境變數設定管理員帳密與簽章密鑰，實現安全、無狀態的身分驗證。

---

## 3. 核心功能與 API 規格

| 方法 | 路徑 | 權限 | 功能說明 |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | 公開 | 回傳後端服務狀態與 Python 版本 |
| `GET` | `/api/projects` | 公開 | 取得作品集清單（支援前端分類篩選與搜尋） |
| `POST` | `/api/tools/text-analyze` | 公開 | 統計字數、行數、閱讀時間與高頻英文關鍵詞 |
| `POST` | `/api/tools/password-check` | 公開 | 計算密碼資訊熵 (Entropy) 與安全強度建議 |
| `POST` | `/api/tools/hash-encode` | 公開 | 計算 SHA-256 / SHA-512 雜湊並進行 Base64 編解碼 |
| `POST` | `/api/auth/login` | 公開 | 驗證管理員帳密並核發 HS256 JWT |
| `GET` | `/api/auth/me` | 需 JWT | 驗證目前 Token 有效性與過期時間 |
| `GET` | `/api/admin/overview` | 需 JWT | 取得後端執行環境摘要資訊 |
| `POST` | `/api/projects` | 需 JWT | 新增作品項目（記憶體暫存展示） |
| `DELETE` | `/api/projects/{id}` | 需 JWT | 刪除指定作品項目 |

---

## 4. 測試與驗證
本專案附帶自動化單元測試與端對端測試（`tests/test_api.py`），涵蓋：
- JWT 簽發、驗證與竄改攔截（`401 Unauthorized`）
- 三項 Python 工具的運算邏輯與例外處理（例如無效 Base64 回傳 `400 Bad Request`）
- 啟動真實 Uvicorn 伺服器進行前後端與登入 CRUD 完整流程測試

執行測試指令：
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## 5. 部署流程總結
1. 透過 `.gitignore` 排除虛擬環境（`.venv/`）與本地密鑰（`.env`）。
2. 將程式碼推送至 GitHub Repository。
3. 於 Vercel 匯入專案，設定 `ADMIN_USERNAME`、`ADMIN_PASSWORD`、`AUTH_SECRET` 環境變數後完成部署。日後每次 `git push` 至 `main` 分支皆會自動觸發重新部署。
