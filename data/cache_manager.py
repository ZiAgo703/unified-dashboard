"""파일 기반 캐시 — parquet / JSON 저장·로드"""
from __future__ import annotations

import json
from datetime import datetime, date
from pathlib import Path
from typing import Any

import pandas as pd

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_DIR.mkdir(exist_ok=True)


def _path(name: str, ext: str = "parquet") -> Path:
    return CACHE_DIR / f"{name}.{ext}"


# ── DataFrame 캐시 ──────────────────────────────────────────────

def save_df(name: str, df: pd.DataFrame) -> None:
    df.to_parquet(_path(name), index=True)


def load_df(name: str) -> pd.DataFrame | None:
    p = _path(name)
    if not p.exists():
        return None
    try:
        return pd.read_parquet(p)
    except Exception:
        return None


# ── JSON 캐시 ──────────────────────────────────────────────────

def save_json(name: str, data: Any) -> None:
    with open(_path(name, "json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def load_json(name: str) -> Any | None:
    p = _path(name, "json")
    if not p.exists():
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


# ── 타임스탬프 ─────────────────────────────────────────────────

def save_timestamp(name: str) -> None:
    save_json(f"_ts_{name}", {"updated_at": datetime.now().isoformat()})


def load_timestamp(name: str) -> str:
    data = load_json(f"_ts_{name}")
    return data["updated_at"] if data else "없음"
