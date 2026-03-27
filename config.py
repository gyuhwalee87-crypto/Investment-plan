from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

load_dotenv()


@dataclass
class StockConfig:
    symbol: str
    name: str
    market: str      # "KR" | "US"
    exchange: str    # "KOSPI" | "KOSDAQ" | "NYSE" | "NASDAQ" | "INDEX"


@dataclass
class AppConfig:
    anthropic_api_key: str
    schedule_time: str
    run_on_start: bool
    save_report: bool
    report_dir: str
    lookback_days: int
    korean_stocks: List[StockConfig]
    us_stocks: List[StockConfig]
    model_id: str = "claude-sonnet-4-6"


KOREAN_STOCKS: List[StockConfig] = [
    StockConfig("KS11",   "KOSPI 지수",        "KR", "INDEX"),
    StockConfig("KQ11",   "KOSDAQ 지수",       "KR", "INDEX"),
    StockConfig("005930", "삼성전자",           "KR", "KOSPI"),
    StockConfig("000660", "SK하이닉스",         "KR", "KOSPI"),
    StockConfig("035420", "NAVER",             "KR", "KOSPI"),
    StockConfig("035720", "카카오",             "KR", "KOSPI"),
    StockConfig("373220", "LG에너지솔루션",      "KR", "KOSPI"),
    StockConfig("005380", "현대차",             "KR", "KOSPI"),
]

US_STOCKS: List[StockConfig] = [
    StockConfig("SPY",  "S&P 500 ETF", "US", "NYSE"),
    StockConfig("QQQ",  "NASDAQ ETF",  "US", "NASDAQ"),
    StockConfig("AAPL", "Apple",       "US", "NASDAQ"),
    StockConfig("NVDA", "NVIDIA",      "US", "NASDAQ"),
    StockConfig("MSFT", "Microsoft",   "US", "NASDAQ"),
    StockConfig("TSLA", "Tesla",       "US", "NASDAQ"),
    StockConfig("META", "Meta",        "US", "NASDAQ"),
    StockConfig("AMZN", "Amazon",      "US", "NASDAQ"),
]


def load_config() -> AppConfig:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise KeyError("ANTHROPIC_API_KEY 환경변수가 설정되지 않았습니다. .env 파일을 확인하세요.")
    return AppConfig(
        anthropic_api_key=api_key,
        schedule_time=os.getenv("SCHEDULE_TIME", "08:00"),
        run_on_start=os.getenv("RUN_ON_START", "true").lower() == "true",
        save_report=os.getenv("SAVE_REPORT", "true").lower() == "true",
        report_dir=os.getenv("REPORT_DIR", "reports"),
        lookback_days=int(os.getenv("LOOKBACK_DAYS", "120")),
        korean_stocks=KOREAN_STOCKS,
        us_stocks=US_STOCKS,
    )
