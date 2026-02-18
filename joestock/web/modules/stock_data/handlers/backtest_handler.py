#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信号组合回测 API Handler
"""

import json
import logging
from tornado import gen

import joestock.web.base as webBase
from joestock.core.backtest import (
    multi_signal_backtest,
    STRATEGY_BASIC,
    STRATEGY_MOMENTUM_THREE_LINE,
    STRATEGY_CHEN_XIAOQUN,
)

logger = logging.getLogger(__name__)


class StockBacktestHandler(webBase.BaseHandler):
    """信号组合回测：多信号融合（MA/RSI/吞没/双重麻烦）回测，返回胜率、盈亏比、收益率、最大回撤等。"""

    @gen.coroutine
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')

            code = self.get_argument('code', default=None, strip=True)
            start_date = self.get_argument('start_date', default=None, strip=True)
            end_date = self.get_argument('end_date', default=None, strip=True)
            initial_capital = float(self.get_argument('initial_capital', default='100000', strip=True))
            signal_threshold = int(self.get_argument('signal_threshold', default='1', strip=True))
            strategy_mode = self.get_argument('strategy_mode', default=STRATEGY_MOMENTUM_THREE_LINE, strip=True)
            if strategy_mode not in (STRATEGY_BASIC, STRATEGY_MOMENTUM_THREE_LINE, STRATEGY_CHEN_XIAOQUN):
                strategy_mode = STRATEGY_MOMENTUM_THREE_LINE
            use_position_size = self.get_argument('use_position_size', default='true', strip=True).lower() == 'true'
            use_win_rate_filter = self.get_argument('use_win_rate_filter', default='true', strip=True).lower() == 'true'
            use_ai_signal = self.get_argument('use_ai_signal', default='false', strip=True).lower() == 'true'
            ai_signal_weight = float(self.get_argument('ai_signal_weight', default='0.15', strip=True))
            commission_pct = float(self.get_argument('commission_pct', default='0', strip=True))
            slippage_pct = float(self.get_argument('slippage_pct', default='0', strip=True))

            if not code:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '缺少参数 code',
                }, ensure_ascii=False))
                return

            initial_capital = max(1000.0, min(initial_capital, 1e9))
            signal_threshold = max(1, min(signal_threshold, 4))
            ai_signal_weight = max(0.10, min(0.20, ai_signal_weight))
            commission_pct = max(0.0, min(commission_pct, 0.01))
            slippage_pct = max(0.0, min(slippage_pct, 0.01))

            perf, _ = multi_signal_backtest(
                code=code,
                start_date=start_date,
                end_date=end_date,
                initial_capital=initial_capital,
                signal_threshold=signal_threshold,
                strategy_mode=strategy_mode,
                use_fetcher=True,
                use_win_rate_filter=use_win_rate_filter,
                use_position_size=use_position_size,
                use_ai_signal=use_ai_signal,
                ai_signal_weight=ai_signal_weight,
                commission_pct=commission_pct,
                slippage_pct=slippage_pct,
            )
            self.write(json.dumps({
                'status': 'ok',
                'data': perf,
            }, ensure_ascii=False, default=str))
        except Exception as e:
            logger.exception("回测请求失败: %s", e)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e),
            }, ensure_ascii=False))
