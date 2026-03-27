from __future__ import annotations
import os
import re
from datetime import date

from config import AppConfig
from technical_analysis import IndicatorResult

# ANSI 컬러 코드
_GREEN  = "\033[92m"
_RED    = "\033[91m"
_YELLOW = "\033[93m"
_CYAN   = "\033[96m"
_BOLD   = "\033[1m"
_RESET  = "\033[0m"

SIGNAL_COLOURS = {
    "BUY":  _GREEN,
    "HOLD": _YELLOW,
    "SELL": _RED,
}

OVERALL_KR = {
    "BUY":  "매수",
    "HOLD": "보유",
    "SELL": "매도",
}

MA_TREND_KR = {
    "BULLISH": "상승 추세 ▲",
    "BEARISH": "하락 추세 ▼",
    "NEUTRAL": "중립 ─",
}

RSI_SIGNAL_KR = {
    "OVERBOUGHT": "과매수",
    "OVERSOLD":   "과매도",
    "NEUTRAL":    "중립",
}

MACD_SIGNAL_KR = {
    "BUY":     "매수",
    "SELL":    "매도",
    "NEUTRAL": "중립",
}


def _signal_str(signal: str) -> str:
    colour = SIGNAL_COLOURS.get(signal, "")
    label  = OVERALL_KR.get(signal, signal)
    return f"{colour}{_BOLD}{label} ({signal}){_RESET}"


def _pct_str(pct: float) -> str:
    colour = _GREEN if pct > 0 else (_RED if pct < 0 else "")
    sign   = "+" if pct > 0 else ""
    return f"{colour}{sign}{pct:.2f}%{_RESET}"


def _fmt_num(val: float | None, decimals: int = 2, comma: bool = True) -> str:
    if val is None:
        return "N/A"
    if comma:
        return f"{val:,.{decimals}f}"
    return f"{val:.{decimals}f}"


def _format_stock_block(r: IndicatorResult) -> str:
    rsi_str  = f"{r.rsi14:.1f}  [{RSI_SIGNAL_KR.get(r.rsi_signal, r.rsi_signal)}]" if r.rsi14 is not None else "N/A"
    macd_str = (
        f"{r.macd_hist:+.4f}  [{MACD_SIGNAL_KR.get(r.macd_signal_s, r.macd_signal_s)}]"
        if r.macd_hist is not None else "N/A"
    )
    lines = [
        f"  {_BOLD}{r.name} ({r.symbol}){_RESET}",
        f"    종가: {_fmt_num(r.latest_close)}  {_pct_str(r.change_pct)}",
        f"    MA5: {_fmt_num(r.ma5):>12}  MA20: {_fmt_num(r.ma20):>12}  MA60: {_fmt_num(r.ma60):>12}",
        f"    RSI(14):   {rsi_str}",
        f"    MACD Hist: {macd_str}",
        f"    이동평균 추세: {MA_TREND_KR.get(r.ma_trend, r.ma_trend)}",
        f"    종합 신호: {_signal_str(r.overall)}  (점수: {r.score:+d}/3)",
        "",
    ]
    return "\n".join(lines)


def _section_header(title: str) -> str:
    bar = "=" * 62
    return f"\n{_BOLD}{_CYAN}{bar}\n  {title}\n{bar}{_RESET}\n"


def build_report(
    results: dict[str, IndicatorResult],
    ai_commentary: str,
    config: AppConfig,
) -> str:
    today = date.today().strftime("%Y년 %m월 %d일")
    header = (
        f"{_BOLD}{'='*62}\n"
        f"  일일 주식 투자 전략 리포트\n"
        f"  {today}\n"
        f"{'='*62}{_RESET}\n"
    )

    kr_symbols = {s.symbol for s in config.korean_stocks}
    us_symbols = {s.symbol for s in config.us_stocks}

    kr_blocks = "".join(
        _format_stock_block(r)
        for sym, r in results.items()
        if sym in kr_symbols
    )
    us_blocks = "".join(
        _format_stock_block(r)
        for sym, r in results.items()
        if sym in us_symbols
    )

    report = (
        header
        + _section_header("한국 주식 (KOSPI / KOSDAQ)")
        + kr_blocks
        + _section_header("미국 주식 (NYSE / NASDAQ)")
        + us_blocks
        + _section_header("AI 투자 전략 분석 (Claude)")
        + ai_commentary
        + "\n\n"
        + f"{_YELLOW}※ 본 리포트는 투자 참고용이며, 투자 손실에 대한 책임은 본인에게 있습니다.{_RESET}\n"
    )
    return report


def print_report(report: str) -> None:
    print(report)


def save_report(report: str, config: AppConfig) -> str:
    os.makedirs(config.report_dir, exist_ok=True)
    filename = os.path.join(
        config.report_dir,
        f"report_{date.today().strftime('%Y%m%d')}.txt",
    )
    # 파일 저장 시 ANSI 코드 제거
    plain = re.sub(r"\033\[[0-9;]*m", "", report)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(plain)
    return filename
