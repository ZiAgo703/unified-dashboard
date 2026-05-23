"""Ollama 기반 아침 AI 브리핑 생성"""
from __future__ import annotations

import logging
from typing import Generator

import httpx

log = logging.getLogger(__name__)


class AIReporter:

    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model    = model

    def is_available(self) -> bool:
        try:
            r = httpx.get(f"{self.base_url}/api/tags", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def generate(self, prompt: str, system: str = "") -> str:
        payload = {
            "model":  self.model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system
        try:
            r = httpx.post(f"{self.base_url}/api/generate", json=payload, timeout=120)
            r.raise_for_status()
            return r.json().get("response", "")
        except Exception as e:
            log.error("Ollama 생성 실패: %s", e)
            return f"[AI 리포트 생성 실패: {e}]"

    def stream(self, prompt: str, system: str = "") -> Generator[str, None, None]:
        payload = {
            "model":  self.model,
            "prompt": prompt,
            "stream": True,
        }
        if system:
            payload["system"] = system
        try:
            with httpx.stream("POST", f"{self.base_url}/api/generate", json=payload, timeout=120) as r:
                import json
                for line in r.iter_lines():
                    if line:
                        data = json.loads(line)
                        if token := data.get("response"):
                            yield token
                        if data.get("done"):
                            break
        except Exception as e:
            yield f"[스트리밍 오류: {e}]"

    def build_morning_prompt(
        self,
        us_snapshot: dict,
        kor_snapshot: dict,
        us_top_picks: list[dict],
        kor_top_picks: list[dict],
    ) -> str:
        us_lines  = "\n".join(f"- {k}: {v['price']:,.2f} ({v['change_pct']:+.2f}%)" for k, v in us_snapshot.items())
        kor_lines = "\n".join(f"- {k}: {v['close']:,.0f} ({v['change_pct']:+.2f}%)" for k, v in kor_snapshot.items())

        us_picks  = "\n".join(
            f"{i+1}. {p.get('ticker','')}: 점수 {p.get('score_total',0):.3f}, "
            f"RSI {p.get('rsi_14',0):.1f}, 5일 수익률 {p.get('ret_5d',0)*100:.1f}%"
            for i, p in enumerate(us_top_picks[:10])
        )
        kor_picks = "\n".join(
            f"{i+1}. {p.get('name', p.get('code',''))}: 점수 {p.get('score_total',0):.3f}"
            for i, p in enumerate(kor_top_picks[:10])
        )

        return f"""오늘 아침 글로벌 주식시장 AI 브리핑을 작성해주세요.

## 현재 시장 상황

**미국 시장:**
{us_lines}

**한국 시장:**
{kor_lines}

## 오늘의 관심 종목

**미국 AI 선별:**
{us_picks}

**한국 AI 선별:**
{kor_picks}

위 데이터를 바탕으로 다음 내용을 마크다운으로 작성해주세요:
1. 시장 종합 진단 (2-3문장)
2. 미국 시장 핵심 포인트 및 주요 종목 분석
3. 한국 시장 핵심 포인트 및 주요 종목 분석
4. 오늘 주목해야 할 리스크 요인
5. 오늘의 투자 전략 제안
"""
