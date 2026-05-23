"""설정 로더 — settings.yaml 기본값 + 환경 변수 오버라이드"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

_CFG: dict | None = None


def load_config(reload: bool = False) -> dict:
    """YAML을 읽고 환경 변수로 오버라이드한 설정 딕셔너리를 반환."""
    global _CFG
    if _CFG is not None and not reload:
        return _CFG

    p = Path(__file__).parent / "settings.yaml"
    with open(p, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # 환경 변수 우선 적용 (Docker / CI 에서 주입)
    _setenv(cfg, "OLLAMA_BASE_URL",    ["ollama",    "base_url"])
    _setenv(cfg, "OLLAMA_MODEL",       ["ollama",    "model"])
    _setenv(cfg, "TELEGRAM_BOT_TOKEN", ["telegram",  "bot_token"])
    _setenv(cfg, "TELEGRAM_CHAT_ID",   ["telegram",  "chat_id"])
    _setenv(cfg, "MORNING_TIME",       ["schedule",  "morning_time"])

    _CFG = cfg
    return cfg


def _setenv(cfg: dict, env_key: str, path: list[str]) -> None:
    val = os.environ.get(env_key)
    if not val:
        return
    node = cfg
    for k in path[:-1]:
        node = node.setdefault(k, {})
    node[path[-1]] = val
