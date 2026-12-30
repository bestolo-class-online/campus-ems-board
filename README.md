# 臺中市校園 EMS 網頁儀表盤（Taichung Campus EMS Dashboard）

將校園 **EMS 能源管理系統** 既有的用電、太陽光電、冷氣、需量／ADR、設備連線、Top 10 排行與氣象資訊，透過 **加密靜態網頁（GitHub Pages）** 或 **校內 FastAPI 即時代理** 安全地呈現於網頁前端儀表盤（支援電腦、平板與電視全螢幕 Kiosk 模式）。

> 參考架構：[cagoooo/ipad-battery-monitor](https://github.com/cagoooo/ipad-battery-monitor)（GitHub Actions 抓資料 ＋ GitHub Secrets 存憑證 ＋ GitHub Pages 放網頁 ＋ Google Apps Script 定時觸發），並**額外加入 AES-256-GCM 前端密碼解密保護**。

---

## 兩種使用模式

| 模式 | 適用情境 | 保密方式 | 說明 |
|---|---|---|---|
| **A. GitHub Pages 加密看板** | 免架主機、打開網址就能看 | GitHub Secrets 存 API 憑證 ＋ **`VIEW_PASSWORD` AES-256-GCM 加密**（無密碼只看到密文） | 由 GitHub Actions（或校內排程）產出 `data.enc.json` 並發布網頁 |
| **B. 校內 FastAPI 即時看板** | 校內區網即時監看（30 秒自動更新） | 僅開放校內網段，憑證只存校內 `.env` | 直接從校內電腦／Docker 啟動 `uvicorn` |

---

## 模式 A：在 GitHub Pages 直接觀看（附密碼加密）

### 步驟 1｜設定 GitHub Secrets

前往儲存庫 **Settings → Secrets and variables → Actions → Secrets**，新增：

| Secret 名稱 | 說明 |
|---|---|
| `VIEW_PASSWORD` | **強烈建議設定！** 打開網頁時要輸入的檢視密碼（用來 AES-256-GCM 加密 `data.enc.json`） |
| `EMS_BASE_URL` | EMS 主機基底網址（例如 `http://x.x.x.x`，不要加結尾斜線） |
| `EMS_TOKEN` | EMS API 唯讀 Token |
| `EMS_SESSION_COOKIE` | 選填：若主機同時檢查 `PHPSESSID` Cookie 再填入 |
| `EMS_PV_DEVICE_ID` | 太陽光電 `kwhHour` 設備代號 |
| `EMS_TOTAL_DEVICE_ID` | 全校總用電 `kwhHour` 設備代號 |
| `EMS_AC_DEVICE_ID` | 選填：冷氣總用電 `kwhHour` 設備代號 |

### 步驟 2｜開啟 GitHub Pages

1. **免費 GitHub 帳號**須先於 **Settings → General → Danger Zone** 將儲存庫設為 **Public**（程式碼已去識別化，資料檔會由 `VIEW_PASSWORD` 加密）。
2. 前往 **Settings → Pages**，**Source** 選擇 **GitHub Actions**。

### 步驟 3｜執行第一次更新

前往 **Actions** 分頁 → 左側選擇 **「EMS 能源看板（自動更新並發布）」** → 點 **Run workflow**。
完成後即可開啟你的專屬網址：

```text
https://<你的GitHub帳號>.github.io/<儲存庫名稱>/
```

打開網頁後會先看到 **「🔒 密碼解鎖看板」** 畫面，輸入 `VIEW_PASSWORD` 即可在本機瀏覽器解密觀看。

> **⚠️ 網路提醒**：若你的 EMS 主機位於台灣學術網路／學校防火牆內，GitHub 雲端主機可能無法直接連入。實測若 Actions 顯示無法連線，只需將 [scripts/fetch_ems.py](scripts/fetch_ems.py) 放到**校內任一台常開電腦排程**執行（會同樣用 `VIEW_PASSWORD` 加密成 `data.enc.json`），再推送至 GitHub 即可！

### 步驟 4（選用）｜用 Google Apps Script 每 30 分鐘觸發

GitHub 內建 `cron` 常有延遲，可參考 [gas/Code.gs](gas/Code.gs) 內註解，設定每 30 分鐘自動觸發一次 workflow。

---

## 模式 B：校內主機／電腦直接啟動（FastAPI 即時模式）

### Python 啟動

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r backend/requirements.txt
cp .env.example .env    # Windows 請用 Copy-Item .env.example .env
uvicorn backend.app:app --host 0.0.0.0 --port 8080
```

### Docker Compose 啟動

```bash
cp .env.example .env
docker compose up -d --build
```

打開瀏覽器前往 `http://127.0.0.1:8080`（校內其他電腦／電視：`http://<主機內網IP>:8080`）。

---

## 電視大廳全螢幕（Kiosk）模式

- 網頁右上角提供 **「↻ 更新」**、**「🌙 深色／☀️ 明亮」**、**「⛶ 全螢幕」** 與 **「🔒 鎖定」** 按鈕。
- 電腦接電視自動全螢幕啟動範例：
  ```bash
  chrome --kiosk --app=https://<你的網址>/
  ```

## 隱私與資安說明

- 本儲存庫**不包含**真實主機 IP、學校名稱、裝置代號、Token、Cookie 或檢視密碼。
- 後端解析 `listWithData` 時採用欄位白名單，**刻意過濾 `CardId`、`CardBalance` 等讀卡機欄位**。
- 錯誤訊息與日誌會自動遮罩 `token=` 與 `PHPSESSID=`。
- 減碳量與種樹數估算係數可透過 `CO2_FACTOR_KG_PER_KWH` 與 `TREE_ABSORB_KG_PER_YEAR` 調整，建議依經濟部能源署最新年度公告值設定。
