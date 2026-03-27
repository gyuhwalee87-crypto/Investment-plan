from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from config import StockConfig


@dataclass
class IndicatorResult:
    symbol: str
    name: str
    latest_close: float
    prev_close: float
    change_pct: float        # (latest - prev) / prev * 100

    ma5:  Optional[float]
    ma20: Optional[float]
    ma60: Optional[float]

    rsi14: Optional[float]

    macd_line:    Optional[float]
    macd_signal:  Optional[float]
    macd_hist:    Optional[float]

    # 파생 신호
    ma_trend:      str   # "BULLISH" | "BEARISH" | "NEUTRAL"
    rsi_signal:    str   # "OVERBOUGHT" | "OVERSOLD" | "NEUTRAL"
    macd_signal_s: str   # "BUY" | "SELL" | "NEUTRAL"
    overall:       str   # "BUY" | "HOLD" | "SELL"
    score:         int   # -3 ~ +3


class TechnicalAnalyzer:

    def analyze(self, symbol: str, name: str, df: pd.DataFrame) -> IndicatorResult:
        close = df["Close"]
        latest = float(close.iloc[-1])
        prev = float(close.iloc[-2]) if len(close) >= 2 else latest
        change_pct = (latest - prev) / prev * 100 if prev != 0 else 0.0

        ma5  = self._sma(close, 5)
        ma20 = self._sma(close, 20)
        ma60 = self._sma(close, 60)
        rsi  = self._rsi(close, 14)
        macd_line, macd_sig, macd_hist = self._macd(close)

        ma_trend      = self._eval_ma(latest, ma5, ma20, ma60)
        rsi_signal    = self._eval_rsi(rsi)
        macd_signal_s = self._eval_macd(macd_hist)
        score         = self._score(ma_trend, rsi_signal, macd_signal_s)
        overall       = self._overall(score)

        return IndicatorResult(
            symbol=symbol,
            name=name,
            latest_close=latest,
            prev_close=prev,
            change_pct=change_pct,
            ma5=ma5,
            ma20=ma20,
            ma60=ma60,
            rsi14=rsi,
            macd_line=macd_line,
            macd_signal=macd_sig,
            macd_hist=macd_hist,
            ma_trend=ma_trend,
            rsi_signal=rsi_signal,
            macd_signal_s=macd_signal_s,
            overall=overall,
            score=score,
        )

    # ── 지표 계산 ──────────────────────────────────────────────────────────────

    @staticmethod
    def _sma(series: pd.Series, period: int) -> Optional[float]:
        if len(series) < period:
            return None
        val = series.rolling(period).mean().iloc[-1]
        return float(val) if not np.isnan(val) else None

    @staticmethod
    def _rsi(series: pd.Series, period: int = 14) -> Optional[float]:
        """Wilder's 지수이동평균 방식 RSI (TradingView 기본값과 동일)."""
        if len(series) < period + 1:
            return None
        delta = series.diff().dropna()
        gain = delta.clip(lower=0)
        loss = (-delta).clip(lower=0)
        avg_g = gain.ewm(com=period - 1, min_periods=period).mean()
        avg_l = loss.ewm(com=period - 1, min_periods=period).mean()
        rs = avg_g / avg_l.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        val = rsi.iloc[-1]
        return float(val) if not np.isnan(val) else None

    @staticmethod
    def _macd(
        series: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
    ) -> tuple[Optional[float], Optional[float], Optional[float]]:
        if len(series) < slow + signal:
            return None, None, None
        ema_fast  = series.ewm(span=fast,   adjust=False).mean()
        ema_slow  = series.ewm(span=slow,   adjust=False).mean()
        macd_line = ema_fast - ema_slow
        sig_line  = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - sig_line
        return (
            float(macd_line.iloc[-1]),
            float(sig_line.iloc[-1]),
            float(histogram.iloc[-1]),
        )

    # ── 신호 평가 ──────────────────────────────────────────────────────────────

    @staticmethod
    def _eval_ma(
        close: float,
        ma5: Optional[float],
        ma20: Optional[float],
        ma60: Optional[float],
    ) -> str:
        if None in (ma5, ma20, ma60):
            return "NEUTRAL"
        if close > ma5 > ma20 > ma60:
            return "BULLISH"
        if close < ma5 < ma20 < ma60:
            return "BEARISH"
        return "NEUTRAL"

    @staticmethod
    def _eval_rsi(rsi: Optional[float]) -> str:
        if rsi is None:
            return "NEUTRAL"
        if rsi >= 70:
            return "OVERBOUGHT"
        if rsi <= 30:
            return "OVERSOLD"
        return "NEUTRAL"

    @staticmethod
    def _eval_macd(hist: Optional[float]) -> str:
        if hist is None:
            return "NEUTRAL"
        return "BUY" if hist > 0 else "SELL"

    @staticmethod
    def _score(ma_trend: str, rsi_signal: str, macd_signal: str) -> int:
        score = 0
        score += {"BULLISH": 1, "BEARISH": -1, "NEUTRAL": 0}[ma_trend]
        score += {"OVERSOLD": 1, "OVERBOUGHT": -1, "NEUTRAL": 0}[rsi_signal]
        score += {"BUY": 1, "SELL": -1, "NEUTRAL": 0}[macd_signal]
        return score

    @staticmethod
    def _overall(score: int) -> str:
        if score >= 2:
            return "BUY"
        if score <= -2:
            return "SELL"
        return "HOLD"


def analyze_all(
    stock_data: dict[str, pd.DataFrame],
    all_stocks: list[StockConfig],
) -> dict[str, IndicatorResult]:
    """모든 종목에 대해 기술적 분석을 수행하고 {symbol: IndicatorResult} 반환."""
    name_map = {s.symbol: s.name for s in all_stocks}
    analyzer = TechnicalAnalyzer()
    return {
        sym: analyzer.analyze(sym, name_map.get(sym, sym), df)
        for sym, df in stock_data.items()
    }
