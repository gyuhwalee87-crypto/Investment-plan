#!/usr/bin/env python3
"""
일일 주식 투자 전략 시스템

사용법:
  python main.py              # 즉시 1회 실행
  python main.py --once       # 즉시 1회 실행 (명시적)
  python main.py --schedule   # 매일 SCHEDULE_TIME에 자동 실행
"""
from __future__ import annotations
import argparse
import logging
import time

import schedule

from config import load_config
from data_fetcher import fetch_all
from technical_analysis import analyze_all
from strategy_generator import StrategyGenerator
from report_formatter import build_report, print_report, save_report

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")


def run_pipeline() -> None:
    """데이터 수집 → 기술적 분석 → AI 전략 생성 → 리포트 출력 파이프라인 실행."""
    logger.info("=" * 50)
    logger.info("일일 투자 전략 파이프라인 시작")
    logger.info("=" * 50)

    config = load_config()

    # 1. 시장 데이터 수집
    logger.info("시장 데이터 수집 중...")
    stock_data = fetch_all(config)
    if not stock_data:
        logger.error("수집된 데이터가 없습니다. 네트워크 연결을 확인하세요.")
        return
    logger.info("총 %d개 종목 데이터 수집 완료", len(stock_data))

    # 2. 기술적 분석
    logger.info("기술적 지표 분석 중...")
    all_stocks = config.korean_stocks + config.us_stocks
    results = analyze_all(stock_data, all_stocks)
    logger.info("%d개 종목 분석 완료", len(results))

    # 3. AI 투자 전략 생성
    logger.info("Claude AI 투자 전략 생성 중...")
    generator = StrategyGenerator(config)
    ai_commentary = generator.generate(results)

    # 4. 리포트 출력
    report = build_report(results, ai_commentary, config)
    print_report(report)

    if config.save_report:
        path = save_report(report, config)
        logger.info("리포트 저장 완료: %s", path)

    logger.info("파이프라인 완료")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="일일 한국/미국 주식 투자 전략 시스템",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python main.py              일회성 실행
  python main.py --once       일회성 실행 (명시적)
  python main.py --schedule   매일 자동 실행 (SCHEDULE_TIME 설정 필요)
        """,
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--schedule",
        action="store_true",
        help="스케줄러 모드: 매일 설정된 시간에 자동 실행",
    )
    group.add_argument(
        "--once",
        action="store_true",
        help="즉시 1회 실행 후 종료",
    )
    args = parser.parse_args()

    # config 검증 (API 키 누락 시 조기 종료)
    config = load_config()

    if args.schedule:
        logger.info("스케줄러 모드 시작: 매일 %s KST에 실행", config.schedule_time)
        if config.run_on_start:
            logger.info("시작 시 즉시 실행 (RUN_ON_START=true)")
            run_pipeline()
        schedule.every().day.at(config.schedule_time).do(run_pipeline)
        logger.info("스케줄 등록 완료. 대기 중... (종료: Ctrl+C)")
        try:
            while True:
                schedule.run_pending()
                time.sleep(30)
        except KeyboardInterrupt:
            logger.info("스케줄러 종료")
    else:
        # --once 또는 기본 실행
        run_pipeline()


if __name__ == "__main__":
    main()
