"""스케줄러 상시 실행 — schedule 라이브러리 사용"""
from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("scheduler")

import schedule
from config.loader import load_config

CFG = load_config()
MORNING_TIME = CFG["schedule"]["morning_time"]


def run_morning():
    log.info("아침 분석 실행 시작")
    try:
        from scheduler.morning_runner import run
        run()
    except Exception as e:
        log.error(f"아침 분석 오류: {e}", exc_info=True)


def main():
    log.info(f"스케줄러 시작 — 매일 {MORNING_TIME} KST 아침 분석 실행")
    schedule.every().day.at(MORNING_TIME).do(run_morning)

    # 시작 시 즉시 1회 실행 여부 (인수로 제어)
    if "--run-now" in sys.argv:
        log.info("즉시 1회 실행 (--run-now)")
        run_morning()

    log.info("대기 중... (Ctrl+C로 종료)")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
