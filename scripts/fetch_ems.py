"""GitHub Actions / 本機排程用：抓取校園 EMS 資料並輸出靜態 JSON（支援 AES-256-GCM 加密）。

特色：
- 預設直接沿用 backend/ems_client.py 的實機解析邏輯（含欄位白名單與憑證遮罩）。
- 若有設定環境變數 VIEW_PASSWORD（建議放 GitHub Secrets），會使用
  PBKDF2-SHA256 + AES-256-GCM 將資料加密為 data.enc.json，
  即使 GitHub Pages 為公開網址，無密碼也無法解讀學校能源數據。
- 不會在終端日誌印出 EMS_TOKEN、EMS_SESSION_COOKIE 或 VIEW_PASSWORD。
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.ems_client import EMSClient, redact_text  # noqa: E402


def encrypt_payload(data: dict[str, Any], password: str, iterations: int = 200_000) -> dict[str, Any]:
    """使用 PBKDF2-SHA256 + AES-256-GCM 加密 JSON 資料（與瀏覽器 Web Crypto API 相容）。"""
    try:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    except ImportError as exc:
        raise RuntimeError(
            "加密模式需要 cryptography 套件，請先執行：pip install cryptography"
        ) from exc

    plaintext = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    salt = os.urandom(16)
    iv = os.urandom(12)

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    key = kdf.derive(password.encode("utf-8"))
    ciphertext = AESGCM(key).encrypt(iv, plaintext, None)

    return {
        "v": 1,
        "alg": "AES-256-GCM",
        "kdf": "PBKDF2-SHA256",
        "iter": iterations,
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "ct": base64.b64encode(ciphertext).decode("ascii"),
    }


async def run(args: argparse.Namespace) -> int:
    load_dotenv(ROOT_DIR / ".env")

    # 依命令列參數覆蓋 EMS_MODE（auto 會依是否有 EMS_TOKEN 自動判斷）
    env_mode = os.getenv("EMS_MODE", "mock").strip().lower()
    token = os.getenv("EMS_TOKEN", "").strip()
    if args.mode == "auto":
        if token and token != "REPLACE_WITH_YOUR_EMS_TOKEN":
            os.environ["EMS_MODE"] = "live"
        else:
            os.environ["EMS_MODE"] = "mock"
    elif args.mode in ("mock", "live"):
        os.environ["EMS_MODE"] = args.mode
    else:
        os.environ["EMS_MODE"] = env_mode

    client = EMSClient()
    data = await client.get_dashboard(force_refresh=True)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    plain_path = out_dir / "data.json"
    enc_path = out_dir / "data.enc.json"
    view_password = os.getenv("VIEW_PASSWORD", "")

    if view_password:
        encrypted = encrypt_payload(data, view_password)
        enc_path.write_text(json.dumps(encrypted, ensure_ascii=False, indent=2), encoding="utf-8")
        if plain_path.exists():
            plain_path.unlink()
        print(f"[OK] 已加密輸出至 {enc_path}（mode={data.get('mode')}, status={data.get('status')}）")
    else:
        plain_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        if enc_path.exists():
            enc_path.unlink()
        print(f"[OK] 已輸出明文至 {plain_path}（mode={data.get('mode')}, status={data.get('status')}）")
        print("[WARN] 未設定 VIEW_PASSWORD，data.json 將直接公開於 GitHub Pages。")

    if data.get("warnings"):
        for w in data["warnings"]:
            print(f"[WARN] {redact_text(str(w))}")

    if args.strict_live and os.environ.get("EMS_MODE") == "live" and data.get("status") == "error":
        print("[ERROR] 實機連線失敗（strict-live 模式中斷）。", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="抓取 EMS 儀表盤資料並輸出為靜態或加密 JSON")
    parser.add_argument("--out-dir", default="site", help="輸出資料夾（預設 site）")
    parser.add_argument(
        "--mode",
        choices=("auto", "mock", "live"),
        default="auto",
        help="資料模式（預設 auto：有 EMS_TOKEN 時使用 live，否則使用 mock）",
    )
    parser.add_argument(
        "--strict-live",
        action="store_true",
        help="live 模式下若完全無法連線則回傳非零結束碼",
    )
    args = parser.parse_args()
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
