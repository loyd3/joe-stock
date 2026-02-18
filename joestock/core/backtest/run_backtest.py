#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信号组合回测命令行入口
用法：
  python -m joestock.core.backtest.run_backtest --code 000001 --start 2020-01-01 --end 2024-01-01
  python -m joestock.core.backtest.run_backtest --code 000001  # 默认近4年
"""

import argparse
import logging
import sys

from .multi_signal_backtest import multi_signal_backtest

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='信号组合回测（MA/RSI/吞没/双重麻烦）')
    parser.add_argument('--code', '-c', required=True, help='股票代码')
    parser.add_argument('--start', '-s', default=None, help='开始日期 YYYY-MM-DD，默认 4 年前')
    parser.add_argument('--end', '-e', default=None, help='结束日期 YYYY-MM-DD，默认今天')
    parser.add_argument('--capital', type=float, default=100000, help='初始资金')
    parser.add_argument('--threshold', type=int, default=2, help='至少几个信号一致才交易 (1~4)')
    parser.add_argument('--strategy', default='momentum_three_line',
                        choices=['basic', 'momentum_three_line', 'chen_xiaoqun'],
                        help='策略模式: basic=基本信号, momentum_three_line=动量三线, chen_xiaoqun=陈小群龙头')
    parser.add_argument('--no-win-rate-filter', action='store_true', help='关闭顺势/RSI胜率过滤')
    parser.add_argument('--commission', type=float, default=0, help='单边手续费率，如 0.0003 表示万三')
    parser.add_argument('--slippage', type=float, default=0, help='单边滑点率，如 0.001 表示0.1%%')
    args = parser.parse_args()

    perf, df = multi_signal_backtest(
        code=args.code,
        start_date=args.start,
        end_date=args.end,
        initial_capital=args.capital,
        signal_threshold=min(4, max(1, args.threshold)),
        strategy_mode=args.strategy,
        use_fetcher=True,
        use_win_rate_filter=not args.no_win_rate_filter,
        commission_pct=max(0, min(args.commission, 0.01)),
        slippage_pct=max(0, min(args.slippage, 0.01)),
    )
    if df.empty and perf.get('error'):
        logger.error('回测失败: %s', perf.get('error', '无数据'))
        sys.exit(1)
    logger.info('=' * 50)
    logger.info('策略回测业绩报告')
    logger.info('=' * 50)
    for k, v in perf.items():
        if k != 'error':
            logger.info('%s: %s', k, v)
    logger.info('=' * 50)
    return 0


if __name__ == '__main__':
    sys.exit(main())
