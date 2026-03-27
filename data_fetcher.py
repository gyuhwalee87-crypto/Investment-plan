from __future__ import annotations
import logging
from datetime import date, timedelta

import pandas as pd

from config import AppConfig, StockConfig

logger = logging.getLogger(__name__)


class DataFetcher:
    def __init__(self, config: AppConfig):
        self.lookback = config.lookback_days

    def _date_range(self) -> tuple[str, str]:
        end = date.today()
        start = end - timedelta(days=self.lookback)
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    def fetch(self, stock: StockConfig) -> pd.DataFrame | None:
        if stock.market == "KR":
            return self._fetch_korean(stock)
        return self._fetch_us(stock)

    def _fetch_korean(self, stock: StockConfig) -> pd.DataFrame | None:
        try:
            import FinanceDataReader as fdr
            start, end = self._date_range()
            df = fdr.DataReader(stock.symbol, start, end)
            return self._normalize(df)
        except Exception as e:
            logger.error("한국 주식 데이터 수집 실패 %s: %s", stock.symbol, e)
            return None

    def _fetch_us(self, stock: StockConfig) -> pd.DataFrame | None:
        start, end = self._date_range()

        # 1차 시도: FinanceDataReader
        try:
            import FinanceDataReader as fdr
            df = fdr.DataReader(stock.symbol, start, end)
            if df is not None and len(df) >= 20:
                return self._normalize(df)
        except Exception as e:
            logger.warning("FDR 미국 주식 수집 실패 %s: %s → yfinance 시도", stock.symbol, e)

        # 2차 시도: yfinance
        try:
            import yfinance as yf
            ticker = yf.Ticker(stock.symbol)
            df = ticker.history(period=f"{self.lookback}d", auto_adjust=True)
            return self._normalize(df)
        except Exception as e:
            logger.error("yfinance 수집도 실패 %s: %s", stock.symbol, e)
            return None

    @staticmethod
    def _normalize(df: pd.DataFrame) -> pd.DataFrame:
        """컬럼명 표준화 및 필수 컬럼 보장."""
        if df is None or df.empty:
            return None

        # 컬럼명 첫 글자 대문자 통일
        col_map = {c: c.capitalize() for c in df.columns}
        df = df.rename(columns=col_map)

        # Volume이 없는 지수 등을 위해 0으로 채움
        for col in ["Open", "High", "Low", "Close", "Volume"]:
            if col not in df.columns:
                df[col] = 0

        df = df[["Open", "High", "Low", "Close", "Volume"]]
        df = df.dropna(subset=["Close"])
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        return df


def fetch_all(config: AppConfig) -> dict[str, pd.DataFrame]:
    """모든 종목 데이터를 수집하여 {symbol: DataFrame} 딕셔너리로 반환."""
    fetcher = DataFetcher(config)
    results: dict[str, pd.DataFrame] = {}
    all_stocks = config.korean_stocks + config.us_stocks

    for stock in all_stocks:
        df = fetcher.fetch(stock)
        if df is not None and len(df) >= 20:
            results[stock.symbol] = df
            logger.info("수집 완료: %s (%s) - %d일 데이터", stock.name, stock.symbol, len(df))
        else:
            logger.warning("데이터 부족으로 건너뜀: %s (%s)", stock.name, stock.symbol)

    return results
