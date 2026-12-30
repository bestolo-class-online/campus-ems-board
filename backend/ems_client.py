"""唯讀 EMS API 客戶端與快取層。

支援兩種模式：
- mock: 產生貼近實際校園 EMS 的模擬資料，方便開發與預覽。
- live: 由後端以唯讀 GET 方式讀取 EMS 網站 JSON API，並將結果快取，
        避免前端直接暴露 Token 或頻繁請求原主機。
"""

from __future__ import annotations

import logging
import math
import os
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

logger = logging.getLogger(__name__)

TW_TZ = timezone(timedelta(hours=8))
TOKEN_RE = re.compile(r"(token=|PHPSESSID=)[^&\s;]+", re.IGNORECASE)


def redact_text(value: str) -> str:
    """移除日誌或錯誤訊息中可能出現的 token / PHPSESSID 參數值。"""
    return TOKEN_RE.sub(r"\1<REDACTED>", value)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    return _safe_float(os.getenv(name, default), default)


def _env_int(name: str, default: int) -> int:
    return _safe_int(os.getenv(name, default), default)


def build_mock_dashboard(config: dict[str, Any]) -> dict[str, Any]:
    """依據實際校園 EMS 畫面欄位產生模擬資料。"""
    now = datetime.now(TW_TZ)
    current_hour = now.hour

    # 24 小時（0~23）每小時統計（尚未到達的時段為 None）
    base_total = [
        13.2, 14.5, 12.8, 14.1, 15.0, 15.8, 16.9, 34.8,
        64.5, 71.2, 76.4, 78.0, 79.1, 56.8, 62.9, 48.2,
        29.4, 19.6, 16.5, 15.2, 14.8, 14.0, 13.6, 13.1,
    ]
    base_ac = [
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3,
        0.5, 0.8, 0.7, 0.4, 0.3, 0.2, 0.3, 0.2,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    ]
    base_pv = [
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.8, 12.5,
        28.4, 44.2, 56.0, 62.8, 60.5, 48.2, 29.6, 14.0,
        2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    ]

    # 輕微時間波動讓自動更新時看起來更生動
    wave = math.sin(now.minute / 60 * math.tau)
    total_series = [
        round(max(0.0, v + (wave * 1.4 if v > 15 else 0.0)), 2) if h <= current_hour else None
        for h, v in enumerate(base_total)
    ]
    ac_series = [
        round(max(0.0, v), 2) if h <= current_hour else None
        for h, v in enumerate(base_ac)
    ]
    pv_series = [
        round(max(0.0, v + (wave * 2.1 if v > 5 else 0.0)), 2) if h <= current_hour else None
        for h, v in enumerate(base_pv)
    ]

    total_today = round(sum(v for v in total_series if v is not None), 3)
    ac_today = round(sum(v for v in ac_series if v is not None), 3)
    pv_today = round(sum(v for v in pv_series if v is not None), 3)

    # 年度累計（依日期比例估算）
    day_of_year = now.timetuple().tm_yday
    pv_month = round(18418.375 + max(0.0, pv_today - 360.0), 3)
    pv_year = round(pv_month * max(1, min(12, now.month)) * 0.88, 2)
    total_month = round(20485.875 + max(0.0, total_today - 632.5), 3)
    total_year = round(total_month * max(1, min(12, now.month)) * 0.92, 2)
    ac_month = round(434.563 + max(0.0, ac_today - 3.672), 3)
    ac_year = round(ac_month * max(1, min(12, now.month)) * 1.15, 2)

    co2_factor = config["co2_factor_kg_per_kwh"]
    tree_kg = config["tree_absorb_kg_per_year"]
    co2_saved_kg = round(pv_year * co2_factor, 1)
    trees_equiv = round(co2_saved_kg / tree_kg) if tree_kg > 0 else 0

    return {
        "mode": "mock",
        "status": "ok",
        "message": "模擬資料預覽中（請於 .env 設定 EMS_MODE=live 與 EMS_TOKEN 以串接實機）",
        "updatedAt": now.isoformat(timespec="seconds"),
        "school": {
            "area": config["school_area"],
            "name": config["school_name"],
            "title": config["dashboard_title"],
            "subtitle": config["dashboard_subtitle"],
        },
        "weather": {
            "condition": "多雲時晴",
            "temperatureC": 21,
            "humidityPct": 78,
            "windKmh": 3,
            "source": "mock",
        },
        "energy": {
            "total": {
                "todayKwh": total_today,
                "monthKwh": total_month,
                "yearKwh": total_year,
            },
            "ac": {
                "todayKwh": ac_today,
                "monthKwh": ac_month,
                "yearKwh": ac_year,
            },
            "pv": {
                "todayKwh": pv_today,
                "monthKwh": pv_month,
                "yearKwh": pv_year,
            },
            "carbon": {
                "co2SavedKg": co2_saved_kg,
                "treesEquivalent": trees_equiv,
                "co2FactorKgPerKwh": co2_factor,
                "treeAbsorbKgPerYear": tree_kg,
                "dayOfYear": day_of_year,
            },
        },
        "demand": {
            "contractKw": 0,
            "currentKw": 0,
            "loadRatioPct": 0,
            "adrResponse": "不同意",
            "adrPlan": "無執行中方案",
        },
        "devices": {
            "mainMeter": {"online": 1, "total": 1},
            "acMainMeter": {"online": 1, "total": 1},
            "pvMeter": {"online": 1, "total": 1},
            "commAc": {"online": 39, "total": 124, "running": 0},
            "irAc": {"online": 0, "total": 0},
            "subMeter": {"online": 60, "total": 61, "running": 20},
            "computeUnit": {"online": 1, "total": 1},
            "gatewayUnit": {"online": 60, "total": 61},
            "signage": {"online": 1, "total": 1},
        },
        "hourly": {
            "labels": [f"{h:02d}" for h in range(24)],
            "totalKwh": total_series,
            "acKwh": ac_series,
            "pvKwh": pv_series,
        },
        "buildingGroups": [
            {"name": "A棟", "kw": 0.51},
            {"name": "B棟", "kw": 0.93},
            {"name": "C棟", "kw": 0.76},
            {"name": "D棟", "kw": 0.00},
        ],
        "topRooms": [
            {"rank": 1, "code": "B48", "alias": "B48", "kwh": 0.160},
            {"rank": 2, "code": "A42", "alias": "A42", "kwh": 0.110},
            {"rank": 3, "code": "C43", "alias": "C43", "kwh": 0.110},
            {"rank": 4, "code": "C45", "alias": "C45", "kwh": 0.110},
            {"rank": 5, "code": "B24", "alias": "B24", "kwh": 0.110},
            {"rank": 6, "code": "B25", "alias": "B25", "kwh": 0.110},
            {"rank": 7, "code": "B34", "alias": "B34", "kwh": 0.110},
            {"rank": 8, "code": "B36", "alias": "B36", "kwh": 0.110},
            {"rank": 9, "code": "C12", "alias": "C12", "kwh": 0.110},
            {"rank": 10, "code": "B21", "alias": "B21", "kwh": 0.110},
        ],
        "notice": config["notice_text"],
        "warnings": [],
    }


def _extract_hourly_series(payload: Any) -> list[float | None]:
    """解析 kwhHour API 回傳結構。

    已確認實機格式：
        {"result": 0, "vals": [{"val": 13.625, "time": "2026-12-29 00:00:00"}, ...]}
    同時保留對其他常見陣列/字典格式的容錯支援。
    """
    series: list[float | None] = [None] * 24
    if payload is None:
        return series

    records: Any = payload
    if isinstance(payload, dict):
        if "vals" in payload and isinstance(payload["vals"], list):
            if payload.get("result") not in (None, 0):
                return series
            records = payload["vals"]
        else:
            for key in ("data", "result", "list", "rows", "items", "records"):
                if key in payload and isinstance(payload[key], (list, dict)):
                    records = payload[key]
                    break

    if isinstance(records, dict):
        for k, v in records.items():
            hour = _parse_hour_key(str(k))
            if hour is not None:
                series[hour] = round(_safe_float(v), 3)
        return series

    if isinstance(records, list):
        for idx, item in enumerate(records):
            if isinstance(item, (int, float)):
                if 0 <= idx < 24:
                    series[idx] = round(float(item), 3)
            elif isinstance(item, dict):
                hour = None
                for hk in ("time", "hour", "dateTime", "datetime", "date", "x", "label", "startTime"):
                    if hk in item and item[hk] is not None:
                        hour = _parse_hour_key(str(item[hk]))
                        if hour is not None:
                            break
                if hour is None and 0 <= idx < 24:
                    hour = idx

                val = None
                for vk in ("val", "kwh", "value", "y", "energy", "total", "kwhHour", "diff"):
                    if vk in item and item[vk] is not None:
                        val = _safe_float(item[vk])
                        break
                if hour is not None and val is not None:
                    series[hour] = round(val, 3)

    return series


# 僅提取儀表盤所需之安全數值節點（刻意忽略 CardId / CardBalance 等卡片敏感欄位）
_ALLOWED_NODE_IDS = {
    "kwTotal",
    "kwhHour",
    "kwhToday",
    "kwhThisMonth",
    "kwhThisYear",
    "w",
    "demand",
    "demandMaxToday",
    "demandMaxMonth",
    "sw",
    "v",
    "a",
    "pf",
    "freq",
    "meter_time",
}


def _parse_device_nodes(device: dict[str, Any]) -> dict[str, Any]:
    """將單一設備的 nodes 陣列轉為 {nodeid: val} 字典（僅保留白名單欄位）。"""
    result: dict[str, Any] = {}
    for node in device.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        node_id = str(node.get("nodeid") or "").strip()
        if node_id in _ALLOWED_NODE_IDS:
            result[node_id] = node.get("val")
    return result


def _parse_submeters(payload: Any) -> dict[str, Any] | None:
    """解析 /device/listWithData?tags=分電表 回傳結構。

    已確認實機格式：
        {"result": 0, "devs": [{"id": ..., "name": ..., "online": 1, "attrs": {...}, "nodes": [...]}]}
    """
    if not isinstance(payload, dict):
        return None
    if payload.get("result") not in (None, 0):
        return None
    devs = payload.get("devs")
    if not isinstance(devs, list):
        return None

    total = len(devs)
    online = 0
    running = 0
    sum_today = 0.0
    sum_month = 0.0
    sum_year = 0.0
    room_entries: list[dict[str, Any]] = []
    building_kw: dict[str, float] = {}
    school_area = ""
    school_name = ""

    for dev in devs:
        if not isinstance(dev, dict):
            continue
        attrs = dev.get("attrs") if isinstance(dev.get("attrs"), dict) else {}
        if not school_area and attrs.get("區域"):
            school_area = str(attrs["區域"]).strip()
        if not school_name and attrs.get("學校"):
            school_name = str(attrs["學校"]).strip()

        is_online = _safe_int(dev.get("online"), 0) == 1
        nodes = _parse_device_nodes(dev)

        if is_online:
            online += 1
            if _safe_int(nodes.get("sw"), 0) == 1:
                running += 1

        kwh_today = max(0.0, _safe_float(nodes.get("kwhToday"), 0.0))
        kwh_month = max(0.0, _safe_float(nodes.get("kwhThisMonth"), 0.0))
        kwh_year = max(0.0, _safe_float(nodes.get("kwhThisYear"), 0.0))
        sum_today += kwh_today
        sum_month += kwh_month
        sum_year += kwh_year

        watts = max(0.0, _safe_float(nodes.get("w"), 0.0))
        building = str(attrs.get("棟名") or "").strip()
        if building:
            building_kw[building] = building_kw.get(building, 0.0) + (watts / 1000.0)

        code = str(attrs.get("班號") or "").strip()
        raw_name = str(dev.get("name") or "").strip()
        alias = code or raw_name.replace("-分電表", "").strip()
        if code or raw_name:
            room_entries.append({
                "code": code or alias,
                "alias": alias,
                "kwh": round(kwh_today, 3),
            })

    room_entries.sort(key=lambda r: (-r["kwh"], r["code"]))
    top_rooms = [
        {"rank": i + 1, "code": r["code"], "alias": r["alias"], "kwh": r["kwh"]}
        for i, r in enumerate(room_entries[:10])
    ]

    groups = [
        {"name": b_name, "kw": round(b_kw, 2)}
        for b_name, b_kw in sorted(building_kw.items())
    ]

    return {
        "subMeter": {"online": online, "total": total, "running": running},
        "acSummaryFallback": {
            "todayKwh": round(sum_today, 3),
            "monthKwh": round(sum_month, 3),
            "yearKwh": round(sum_year, 2),
        },
        "topRooms": top_rooms,
        "buildingGroups": groups,
        "schoolArea": school_area,
        "schoolName": school_name,
    }


def _parse_device_count(payload: Any) -> dict[str, dict[str, int]] | None:
    """解析 listDeviceCount 回傳結構（byType）。

    已確認實機格式：
        {"result": 0, "byType": {"MainElectricMeter": {"online": 1, "total": 1}, ...}}
    """
    if not isinstance(payload, dict) or payload.get("result") not in (None, 0):
        return None
    by_type = payload.get("byType")
    if not isinstance(by_type, dict):
        return None

    mapping = {
        "mainMeter": "MainElectricMeter",
        "acMainMeter": "AirCon_MainElectricMeter",
        "pvMeter": "PV_MainElectricMeter",
        "commAc": "TaiSEAI",
        "irAc": "IR",
        "subMeter": "ElectricMeter",
        "gatewayUnit": "Gateway",
        "signage": "ESD",
    }
    parsed: dict[str, dict[str, int]] = {}
    for target_key, source_key in mapping.items():
        info = by_type.get(source_key)
        if isinstance(info, dict):
            parsed[target_key] = {
                "online": _safe_int(info.get("online"), 0),
                "total": _safe_int(info.get("total"), 0),
            }
    return parsed


def _parse_demand_cfg(payload: Any) -> dict[str, Any] | None:
    """解析 DemanCfg 回傳結構。

    已確認實機格式：
        {"result": 0, "data": {"DemanCfg": [{"data1": {"contract_capacity": 0, ...}}]}}
    """
    if not isinstance(payload, dict) or payload.get("result") not in (None, 0):
        return None
    data_obj = payload.get("data")
    if not isinstance(data_obj, dict):
        return None
    cfg_list = data_obj.get("DemanCfg")
    if not isinstance(cfg_list, list) or not cfg_list:
        return None

    # 優先選擇全域設定（elec_meter_id 為空字串）或第一個非零契約容量
    selected = None
    for entry in cfg_list:
        if not isinstance(entry, dict):
            continue
        d1 = entry.get("data1") if isinstance(entry.get("data1"), dict) else {}
        if selected is None:
            selected = d1
        if str(d1.get("elec_meter_id") or "") == "":
            selected = d1
            break
    if selected is None:
        return None

    contract_kw = _safe_float(selected.get("contract_capacity"), 0.0)
    if contract_kw == 0:
        for entry in cfg_list:
            d1 = (entry.get("data1") if isinstance(entry, dict) else None) or {}
            cap = _safe_float(d1.get("contract_capacity"), 0.0)
            if cap > 0:
                contract_kw = cap
                break

    return {
        "contractKw": round(contract_kw, 2),
        "demandControl": bool(selected.get("demand_control", False)),
    }


def _parse_adr_cfg(payload: Any) -> dict[str, Any] | None:
    """解析 ADRCfg 回傳結構。

    已確認實機格式：
        {"result": 0, "data": {"ADRCfg": [{"data1": {"openadr_react": false}, "data2": {"adr_control": []}}]}}
    """
    if not isinstance(payload, dict) or payload.get("result") not in (None, 0):
        return None
    data_obj = payload.get("data")
    if not isinstance(data_obj, dict):
        return None
    cfg_list = data_obj.get("ADRCfg")
    if not isinstance(cfg_list, list) or not cfg_list:
        return None

    entry = cfg_list[0] if isinstance(cfg_list[0], dict) else {}
    d1 = entry.get("data1") if isinstance(entry.get("data1"), dict) else {}
    d2 = entry.get("data2") if isinstance(entry.get("data2"), dict) else {}

    react = bool(d1.get("openadr_react", False))
    controls = d2.get("adr_control")
    if isinstance(controls, list) and len(controls) > 0:
        plan_text = f"共 {len(controls)} 項執行方案"
    else:
        plan_text = "無執行中方案"

    return {
        "adrResponse": "同意" if react else "不同意",
        "adrPlan": plan_text,
    }


def _parse_hour_key(text: str) -> int | None:
    text = text.strip()
    if text.isdigit():
        h = int(text)
        return h if 0 <= h <= 23 else None
    m = re.search(r"(?:T|\s)(\d{1,2}):\d{2}", text)
    if m:
        h = int(m.group(1))
        return h if 0 <= h <= 23 else None
    m2 = re.match(r"^(\d{1,2}):\d{2}", text)
    if m2:
        h = int(m2.group(1))
        return h if 0 <= h <= 23 else None
    return None


class EMSClient:
    """具備記憶體快取與容錯降級的唯讀 EMS 用戶端。"""

    def __init__(self) -> None:
        self._cache_payload: dict[str, Any] | None = None
        self._cache_ts: float = 0.0

    def get_config(self) -> dict[str, Any]:
        return {
            "mode": os.getenv("EMS_MODE", "mock").strip().lower(),
            "base_url": os.getenv("EMS_BASE_URL", "").rstrip("/"),
            "token": os.getenv("EMS_TOKEN", "").strip(),
            "session_cookie": os.getenv("EMS_SESSION_COOKIE", "").strip(),
            "school_area": os.getenv("SCHOOL_AREA", "示範區").strip(),
            "school_name": os.getenv("SCHOOL_NAME", "示範國小").strip(),
            "dashboard_title": os.getenv("DASHBOARD_TITLE", "校園能源資訊看板").strip(),
            "dashboard_subtitle": os.getenv("DASHBOARD_SUBTITLE", "班班有冷氣，校校會發電").strip(),
            "notice_text": os.getenv(
                "NOTICE_TEXT",
                "節約用電，愛護地球｜離開教室請隨手關燈與關閉冷氣電源。",
            ).strip(),
            "pv_device_id": os.getenv("EMS_PV_DEVICE_ID", "").strip(),
            "total_device_id": os.getenv("EMS_TOTAL_DEVICE_ID", "").strip(),
            "ac_device_id": os.getenv("EMS_AC_DEVICE_ID", "").strip(),
            "building_groups": [
                g.strip() for g in os.getenv("EMS_BUILDING_GROUPS", "A棟,B棟,C棟,D棟").split(",") if g.strip()
            ],
            "device_count_path": os.getenv("EMS_DEVICE_COUNT_PATH", "device/listDeviceCount").strip(),
            "deman_cfg_path": os.getenv("EMS_DEMAN_CFG_PATH", "device/DemanCfg").strip(),
            "adr_cfg_path": os.getenv("EMS_ADR_CFG_PATH", "device/ADRCfg").strip(),
            "poll_interval_seconds": max(15, _env_int("EMS_POLL_INTERVAL_SECONDS", 60)),
            "timeout_seconds": max(3.0, _env_float("EMS_REQUEST_TIMEOUT_SECONDS", 10.0)),
            "ui_refresh_seconds": max(10, _env_int("UI_REFRESH_SECONDS", 30)),
            "co2_factor_kg_per_kwh": _env_float("CO2_FACTOR_KG_PER_KWH", 0.474),
            "tree_absorb_kg_per_year": _env_float("TREE_ABSORB_KG_PER_YEAR", 12.0),
        }

    def get_public_config(self) -> dict[str, Any]:
        """回傳可安全暴露給前端的設定（不包含 Token 或內部憑證）。"""
        cfg = self.get_config()
        return {
            "mode": cfg["mode"],
            "schoolArea": cfg["school_area"],
            "schoolName": cfg["school_name"],
            "dashboardTitle": cfg["dashboard_title"],
            "dashboardSubtitle": cfg["dashboard_subtitle"],
            "noticeText": cfg["notice_text"],
            "refreshSeconds": cfg["ui_refresh_seconds"],
            "pollIntervalSeconds": cfg["poll_interval_seconds"],
            "co2FactorKgPerKwh": cfg["co2_factor_kg_per_kwh"],
            "treeAbsorbKgPerYear": cfg["tree_absorb_kg_per_year"],
        }

    def get_cache_info(self) -> dict[str, Any]:
        if self._cache_payload is None:
            return {"hasCache": False, "cacheAgeSeconds": None}
        return {
            "hasCache": True,
            "cacheAgeSeconds": round(max(0.0, time.monotonic() - self._cache_ts), 1),
        }

    async def get_dashboard(self, force_refresh: bool = False) -> dict[str, Any]:
        cfg = self.get_config()
        now_mono = time.monotonic()

        if (
            not force_refresh
            and self._cache_payload is not None
            and (now_mono - self._cache_ts) < cfg["poll_interval_seconds"]
        ):
            return self._cache_payload

        if cfg["mode"] != "live":
            payload = build_mock_dashboard(cfg)
            self._cache_payload = payload
            self._cache_ts = now_mono
            return payload

        if not cfg["base_url"] or not cfg["token"] or cfg["token"] == "REPLACE_WITH_YOUR_EMS_TOKEN":
            payload = build_mock_dashboard(cfg)
            payload["status"] = "warning"
            payload["message"] = "尚未設定 EMS_BASE_URL 或有效的 EMS_TOKEN，目前暫以模擬資料顯示。"
            payload["warnings"] = ["missing_ems_credentials"]
            self._cache_payload = payload
            self._cache_ts = now_mono
            return payload

        try:
            payload = await self._fetch_live_dashboard(cfg)
            self._cache_payload = payload
            self._cache_ts = now_mono
            return payload
        except Exception as exc:
            err_text = redact_text(str(exc))
            logger.warning("抓取 EMS 實機資料失敗: %s", err_text)
            if self._cache_payload is not None:
                stale = dict(self._cache_payload)
                stale["status"] = "stale"
                stale["message"] = f"暫時無法連線至 EMS 主機，顯示前次快取資料（{err_text}）"
                return stale

            fallback = build_mock_dashboard(cfg)
            fallback["mode"] = "live"
            fallback["status"] = "error"
            fallback["message"] = f"無法連線至 EMS 主機（{err_text}），暫時顯示示範結構。"
            fallback["warnings"] = ["live_fetch_failed"]
            return fallback

    async def _get_json(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        path: str,
        params: dict[str, Any],
    ) -> Any:
        url = f"{base_url}/{path.lstrip('/')}"
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    async def _fetch_live_dashboard(self, cfg: dict[str, Any]) -> dict[str, Any]:
        """唯讀抓取已從 F12 確認之端點。

        目前僅完成 kwhHour 端點骨架；其他端點欄位對應請依 docs/API_MAPPING.md
        補齊 F12 Response JSON 範例後微調。
        """
        now = datetime.now(TW_TZ)
        today_start = now.strftime("%Y-%m-%d 00:00:00")
        today_end = now.strftime("%Y-%m-%d 23:59:59")
        token = cfg["token"]
        base_url = cfg["base_url"]
        warnings: list[str] = []

        # 以模擬結構為底，覆蓋所有成功抓到的實機資料，確保單一端點變更時不白屏
        data = build_mock_dashboard(cfg)
        data["mode"] = "live"
        data["status"] = "ok"
        data["updatedAt"] = now.isoformat(timespec="seconds")
        data["message"] = "已連線至 EMS 唯讀 API"

        headers: dict[str, str] = {"Accept": "application/json"}
        if cfg["session_cookie"]:
            headers["Cookie"] = f"PHPSESSID={cfg['session_cookie']}"

        async with httpx.AsyncClient(timeout=cfg["timeout_seconds"], headers=headers) as client:
            async def fetch_kwh_hour(device_id: str, label: str) -> list[float | None] | None:
                if not device_id:
                    warnings.append(f"未設定 {label} 設備代號")
                    return None
                path = f"device/ListDeviceValueStatistics/{device_id}/kwhHour"
                params = {
                    "token": token,
                    "type": 4,
                    "interval": 2,
                    "startTime": today_start,
                    "endTime": today_end,
                }
                try:
                    raw = await self._get_json(client, base_url, path, params)
                    return _extract_hourly_series(raw)
                except Exception as exc:
                    warnings.append(f"{label} 讀取失敗: {redact_text(str(exc))}")
                    return None

            pv_series = await fetch_kwh_hour(cfg["pv_device_id"], "PV太陽光電")
            if pv_series is not None and any(v is not None for v in pv_series):
                data["hourly"]["pvKwh"] = pv_series
                data["energy"]["pv"]["todayKwh"] = round(sum(v for v in pv_series if v is not None), 3)

            total_series = await fetch_kwh_hour(cfg["total_device_id"], "全校總用電")
            if total_series is not None and any(v is not None for v in total_series):
                data["hourly"]["totalKwh"] = total_series
                data["energy"]["total"]["todayKwh"] = round(sum(v for v in total_series if v is not None), 3)

            ac_series = await fetch_kwh_hour(cfg["ac_device_id"], "冷氣總用電")
            if ac_series is not None and any(v is not None for v in ac_series):
                data["hourly"]["acKwh"] = ac_series
                data["energy"]["ac"]["todayKwh"] = round(sum(v for v in ac_series if v is not None), 3)

            # 讀取分電表即時資料（同時產出分電表連線/運轉數、Top10 排行與各棟別 kW）
            try:
                sub_raw = await self._get_json(
                    client,
                    base_url,
                    "device/listWithData",
                    {"token": token, "tags": "分電表"},
                )
                parsed_sub = _parse_submeters(sub_raw)
                if parsed_sub is not None:
                    sub_running = parsed_sub["subMeter"].get("running", 0)
                    data["devices"]["subMeter"] = parsed_sub["subMeter"]
                    if parsed_sub["topRooms"]:
                        data["topRooms"] = parsed_sub["topRooms"]
                    if parsed_sub["buildingGroups"]:
                        data["buildingGroups"] = parsed_sub["buildingGroups"]
                    if parsed_sub["schoolArea"]:
                        data["school"]["area"] = parsed_sub["schoolArea"]
                    if parsed_sub["schoolName"]:
                        data["school"]["name"] = parsed_sub["schoolName"]
                    # 若未獨立設定冷氣總電表統計裝置，先以分電表加總作為冷氣用電彙整值
                    ac_fb = parsed_sub.get("acSummaryFallback")
                    if ac_fb:
                        if not cfg["ac_device_id"]:
                            data["energy"]["ac"]["todayKwh"] = ac_fb["todayKwh"]
                        data["energy"]["ac"]["monthKwh"] = ac_fb["monthKwh"]
                        data["energy"]["ac"]["yearKwh"] = ac_fb["yearKwh"]
                else:
                    sub_running = data["devices"]["subMeter"].get("running", 0)
                    warnings.append("分電表 listWithData 回傳格式非預期")
            except Exception as exc:
                sub_running = data["devices"]["subMeter"].get("running", 0)
                warnings.append(f"分電表讀取失敗: {redact_text(str(exc))}")

            # 讀取各類設備台數與連線數
            try:
                cnt_raw = await self._get_json(client, base_url, cfg["device_count_path"], {"token": token})
                parsed_cnt = _parse_device_count(cnt_raw)
                if parsed_cnt:
                    for key, info in parsed_cnt.items():
                        merged = dict(info)
                        if key == "subMeter":
                            merged["running"] = sub_running
                        elif key == "commAc":
                            merged["running"] = data["devices"]["commAc"].get("running", 0)
                        data["devices"][key] = merged
            except Exception as exc:
                warnings.append(f"設備台數 listDeviceCount 讀取失敗: {redact_text(str(exc))}")

            # 讀取契約容量設定
            try:
                deman_raw = await self._get_json(client, base_url, cfg["deman_cfg_path"], {"token": token})
                parsed_deman = _parse_demand_cfg(deman_raw)
                if parsed_deman:
                    data["demand"]["contractKw"] = parsed_deman["contractKw"]
                    if parsed_deman["contractKw"] > 0:
                        data["demand"]["loadRatioPct"] = round(
                            (data["demand"]["currentKw"] / parsed_deman["contractKw"]) * 100.0, 1
                        )
            except Exception as exc:
                warnings.append(f"需量設定 DemanCfg 讀取失敗: {redact_text(str(exc))}")

            # 讀取 ADR 反應與方案
            try:
                adr_raw = await self._get_json(client, base_url, cfg["adr_cfg_path"], {"token": token})
                parsed_adr = _parse_adr_cfg(adr_raw)
                if parsed_adr:
                    data["demand"]["adrResponse"] = parsed_adr["adrResponse"]
                    data["demand"]["adrPlan"] = parsed_adr["adrPlan"]
            except Exception as exc:
                warnings.append(f"ADR 設定 ADRCfg 讀取失敗: {redact_text(str(exc))}")

        # 依年度/本日最新 PV 發電量同步估算減碳量與種樹數（若 EMS 未另行提供）
        pv_year_val = _safe_float(data["energy"]["pv"]["yearKwh"], 0.0)
        if pv_year_val > 0 and cfg["tree_absorb_kg_per_year"] > 0:
            co2_kg = round(pv_year_val * cfg["co2_factor_kg_per_kwh"], 1)
            data["energy"]["carbon"]["co2SavedKg"] = co2_kg
            data["energy"]["carbon"]["treesEquivalent"] = round(co2_kg / cfg["tree_absorb_kg_per_year"])

        if warnings:
            data["status"] = "partial"
            data["message"] = "部分實機端點尚未設定或讀取失敗，其餘欄位暫以示範值顯示。"
        data["warnings"] = warnings
        return data
