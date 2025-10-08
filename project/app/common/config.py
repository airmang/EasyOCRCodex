"""애플리케이션 공통 설정."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = PROJECT_ROOT / "app"
ASSETS_DIR = PROJECT_ROOT / "assets"
SAMPLE_TEMPLATE_PATH = ASSETS_DIR / "templates" / "templates.json"

APP_NAME = "SchoolOCR"
LOCAL_APP_DATA = Path(os.environ.get("LOCALAPPDATA", ""))
if LOCAL_APP_DATA:
    APP_DATA_DIR = LOCAL_APP_DATA / APP_NAME
else:
    APP_DATA_DIR = Path.home() / f".{APP_NAME}"

TEMPLATE_DIR = APP_DATA_DIR / "templates"
OUTPUT_DIR = APP_DATA_DIR / "output"
LOG_DIR = APP_DATA_DIR / "logs"
DEFAULT_LOG_PATH = LOG_DIR / "app.log"
SETTINGS_PATH = APP_DATA_DIR / "settings.json"
TEMPLATE_STORE_PATH = TEMPLATE_DIR / "templates.json"

# ORB/정합 관련 설정
ORB_FEATURES = 3000
ORB_SCALE_FACTOR = 1.2
ORB_LEVELS = 8
MATCH_RATIO_THRESHOLD = 0.75
MIN_MATCH_COUNT = 12
HOMOGRAPHY_RANSAC_REPROJ_THRESHOLD = 5.0

DEFAULT_SETTINGS: Dict[str, Any] = {
    "recent_template_id": None,
    "last_open_dir": str(Path.home()),
    "pdf_dpi": 300,
}

for directory in (TEMPLATE_DIR, OUTPUT_DIR, LOG_DIR):
    directory.mkdir(parents=True, exist_ok=True)


def ensure_settings() -> None:
    if not SETTINGS_PATH.exists():
        save_settings(DEFAULT_SETTINGS)


def load_settings() -> Dict[str, Any]:
    ensure_settings()
    try:
        with SETTINGS_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        data = DEFAULT_SETTINGS.copy()
    return {**DEFAULT_SETTINGS, **data}


def save_settings(settings: Dict[str, Any]) -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SETTINGS_PATH.open("w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def update_settings(updates: Dict[str, Any]) -> None:
    settings = load_settings()
    settings.update(updates)
    save_settings(settings)
