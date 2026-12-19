# DevPulse — Python FastAPI + Vercel 前後端分離網站（期末專案）

這是一個專為 **GitHub + Vercel Serverless** 部署設計的 Python 網站架構：
- **前端（`public/`）**：純淨 HTML / CSS / JavaScript，透過 `fetch()` 呼叫後端 API。
- **後端（`api/index.py`）**：Python FastAPI RESTful API，包含作品集資料、文字分析與密碼強度工具，以及無狀態 HS256 JWT 權限驗證。
- **部署設定（`vercel.json`）**：將 `/api/*` 路由轉發至 Python Serverless Function，其餘路徑由 Vercel CDN 提供靜態頁面。

---

## 專案結構

```text
├── api/
│   └── index.py        # FastAPI 後端主程式（API + 本地開發靜態掛載）
├── public/
│   ├── index.html      # 前端頁面
│   ├── styles.css      # 響應式深色主題樣式
│   └── app.js          # 前端互動與 API 串接邏輯
├── .env.example        # 環境變數範例
├── .gitignore
├── requirements.txt    # Python 相依套件
└── vercel.json         # Vercel 路由設定
```

---

## 1. 本地開發與測試（Windows PowerShell）

```powershell
# 建立並啟用虛擬環境
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 安裝套件
pip install -r requirements.txt

# 啟動本地伺服器（同時提供前端與 /api 後端）
uvicorn api.index:app --reload
```

啟動後在瀏覽器開啟 `http://127.0.0.1:8000` 即可使用（API 文件在 `http://127.0.0.1:8000/docs`）。
預設 Demo 管理員帳號：`admin` / 密碼：`demo1234`。

---

## 2. 上傳到 GitHub

1. 在 GitHub 建立一個新的 Repository（不要勾選 README 或 .gitignore，保持空倉庫）。
2. 在專案目錄執行：

```powershell
git init
git add .
git commit -m "Initial commit: DevPulse Python FastAPI + Vercel site"
git branch -M main
git remote add origin https://github.com/<你的帳號>/<你的倉庫名稱>.git
git push -u origin main
```

---

## 3. 部署到 Vercel

1. 登入 [Vercel](https://vercel.com/)，點擊 **Add New... → Project**。
2. 選擇你剛才上傳的 GitHub Repository 並點擊 **Import**。
3. **Framework Preset** 保持 **Other**（不需要填 Build Command，Output Directory 留空）。
4. 展開 **Environment Variables**，建議設定以下環境變數：
   - `ADMIN_USERNAME` = 你的管理員帳號（例如 `admin`）
   - `ADMIN_PASSWORD` = 你的管理員密碼（請設定強密碼）
   - `AUTH_SECRET` = 一串隨機長字串（用於 JWT 簽章）
5. 點擊 **Deploy**，等待約 1 分鐘即可獲得專屬 HTTPS 網址！
