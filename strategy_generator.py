from __future__ import annotations
import json
import logging
from datetime import date

import anthropic

from config import AppConfig
from technical_analysis import IndicatorResult

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """당신은 전문 주식 투자 전략가입니다.
제공된 기술적 지표 데이터를 바탕으로 한국어로 명확하고 실용적인 투자 전략을 제시하세요.

규칙:
- 분석은 객관적이고 데이터에 근거해야 합니다
- 과도한 확신이나 투기적 표현은 삼가세요
- 위험 요소도 반드시 언급하세요
- 각 섹션을 명확하게 구분하여 가독성을 높이세요
- 주식 투자에는 원금 손실 위험이 있음을 항상 유념하세요"""

USER_PROMPT_TEMPLATE = """오늘 날짜: {today}

아래는 한국 및 미국 주식 시장의 기술적 지표 데이터입니다:

```json
{indicators}
```

다음 구조로 분석 리포트를 작성해주세요:

## 1. 시장 전반 개요
KOSPI, KOSDAQ, SPY, QQQ 지수 중심으로 현재 시장 상황을 2~3문장으로 요약하세요.

## 2. 주목할 종목
BUY 또는 SELL 신호가 강한 종목을 최대 3개 선정하여, 각 종목당 신호 근거와 전망을 2~3문장으로 설명하세요.

## 3. 오늘의 투자 전략
구체적인 행동 지침을 5개 이하의 bullet point로 작성하세요.

## 4. 리스크 경고
현재 시장 상황에서 주의해야 할 위험 요소를 2~3가지 언급하세요.
"""


def _build_indicator_json(results: dict[str, IndicatorResult]) -> str:
    data = []
    for sym, r in results.items():
        data.append({
            "symbol":      sym,
            "name":        r.name,
            "close":       round(r.latest_close, 2),
            "change_pct":  round(r.change_pct, 2),
            "MA5":         round(r.ma5,  2) if r.ma5  is not None else None,
            "MA20":        round(r.ma20, 2) if r.ma20 is not None else None,
            "MA60":        round(r.ma60, 2) if r.ma60 is not None else None,
            "RSI14":       round(r.rsi14, 2) if r.rsi14 is not None else None,
            "MACD_hist":   round(r.macd_hist, 4) if r.macd_hist is not None else None,
            "ma_trend":    r.ma_trend,
            "rsi_signal":  r.rsi_signal,
            "macd_signal": r.macd_signal_s,
            "overall":     r.overall,
            "score":       r.score,
        })
    return json.dumps(data, ensure_ascii=False, indent=2)


class StrategyGenerator:
    def __init__(self, config: AppConfig):
        self.client   = anthropic.Anthropic(api_key=config.anthropic_api_key)
        self.model_id = config.model_id

    def generate(self, results: dict[str, IndicatorResult]) -> str:
        indicator_json = _build_indicator_json(results)
        user_message = USER_PROMPT_TEMPLATE.format(
            today=date.today().strftime("%Y년 %m월 %d일"),
            indicators=indicator_json,
        )
        try:
            response = self.client.messages.create(
                model=self.model_id,
                max_tokens=1500,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
            return response.content[0].text
        except anthropic.APIStatusError as e:
            logger.error("Claude API 오류 %s: %s", e.status_code, e.message)
            return f"[AI 분석 오류: API 호출 실패 (HTTP {e.status_code})]"
        except Exception as e:
            logger.error("예상치 못한 Claude 오류: %s", e)
            return f"[AI 분석 오류: {e}]"
