# EMS API 端點盤點與欄位對應紀錄

以下僅記錄**去識別化**的端點路徑與 JSON 欄位結構。實際主機網址、學校名稱、裝置代號與 Token 請一律存於本機 `.env` 或 **GitHub Secrets**，切勿提交到程式碼儲存庫。

## 已確認端點

| 用途 | Method | 路徑範例 | 狀態 |
|---|---|---|---|
| 太陽光電每小時統計 | `GET` | `/device/ListDeviceValueStatistics/<EMS_PV_DEVICE_ID>/kwhHour?token=<REDACTED>&type=4&interval=2&startTime=YYYY-MM-DD%2000:00:00&endTime=YYYY-MM-DD%2023:59:59` | **已完整解析** |
| 全校總用電每小時統計 | `GET` | `/device/ListDeviceValueStatistics/<EMS_TOTAL_DEVICE_ID>/kwhHour?token=<REDACTED>&type=4&interval=2&startTime=YYYY-MM-DD%2000:00:00&endTime=YYYY-MM-DD%2023:59:59` | **已完整解析** |
| 冷氣總用電每小時統計 | `GET` | `/device/ListDeviceValueStatistics/<EMS_AC_DEVICE_ID>/kwhHour?...` | 已支援（設定 `EMS_AC_DEVICE_ID` 即啟用） |
| 分電表／教室即時資料 | `GET` | `/device/listWithData?token=<REDACTED>&tags=分電表` | **已完整解析**（白名單過濾 `CardId`／`CardBalance`） |
| 設備台數與連線數 | `GET` | `/device/listDeviceCount?token=<REDACTED>` | **已完整解析**（`byType`） |
| 契約容量設定 | `GET` | `/device/DemanCfg?token=<REDACTED>` | **已完整解析** |
| ADR 設定與狀態 | `GET` | `/device/ADRCfg?token=<REDACTED>` | **已完整解析** |

## JSON 結構摘要

### `kwhHour`

```json
{
  "result": 0,
  "vals": [
    {"val": 13.625, "time": "YYYY-MM-DD 00:00:00"},
    {"val": 14.75,  "time": "YYYY-MM-DD 01:00:00"}
  ]
}
```

### `listWithData?tags=分電表`

```json
{
  "result": 0,
  "devs": [
    {
      "id": "<DEVICE_ID>",
      "name": "A12-分電表",
      "online": 1,
      "attrs": {
        "學校": "<SCHOOL>",
        "棟名": "A棟",
        "區域": "<AREA>",
        "樓層": "1樓",
        "班號": "A12",
        "設備": "分電表"
      },
      "nodes": [
        {"nodeid": "kwhToday", "val": 0.11},
        {"nodeid": "kwhThisMonth", "val": 4.92},
        {"nodeid": "kwhThisYear", "val": 640.11},
        {"nodeid": "w", "val": 7.328},
        {"nodeid": "sw", "val": 1}
      ]
    }
  ]
}
```

### `listDeviceCount`

```json
{
  "result": 0,
  "byType": {
    "MainElectricMeter": {"online": 1, "total": 1},
    "AirCon_MainElectricMeter": {"online": 1, "total": 1},
    "PV_MainElectricMeter": {"online": 1, "total": 1},
    "TaiSEAI": {"online": 39, "total": 124},
    "IR": {"online": 0, "total": 0},
    "ElectricMeter": {"online": 60, "total": 61},
    "Gateway": {"online": 60, "total": 61},
    "ESD": {"online": 1, "total": 1}
  }
}
```

### `DemanCfg` / `ADRCfg`

```json
{"result": 0, "data": {"DemanCfg": [{"data1": {"contract_capacity": 0, "demand_control": false, "elec_meter_id": ""}}]}}
{"result": 0, "data": {"ADRCfg": [{"data1": {"openadr_react": false}, "data2": {"adr_control": []}}]}}
```

## 隱私與資安原則

- 後端解析 `listWithData` 時採用欄位白名單，**刻意忽略 `CardId`、`CardBalance` 等讀卡機欄位**。
- 錯誤日誌會自動遮罩 `token=` 與 `PHPSESSID=`。
- 在 GitHub Pages 公開部署時，設定 `VIEW_PASSWORD` 會以 **PBKDF2-SHA256 + AES-256-GCM** 將輸出加密為 `site/data.enc.json`。
