#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一信号点 API：与回测同一套算法，返回买卖点供图表使用
"""

import json
import logging
from tornado import gen

import joestock.web.base as webBase
from joestock.core.backtest import get_signal_points, STRATEGY_BASIC, STRATEGY_MOMENTUM_THREE_LINE, STRATEGY_CHEN_XIAOQUN

logger = logging.getLogger(__name__)


class StockSignalsHandler(webBase.BaseHandler):
    """统一信号：返回与回测一致的买卖点列表（双信号共振 + 胜率过滤）。"""

    @gen.coroutine
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')

            code = self.get_argument('code', default=None, strip=True)
            start_date = self.get_argument('start_date', default=None, strip=True)
            end_date = self.get_argument('end_date', default=None, strip=True)
            signal_threshold = int(self.get_argument('signal_threshold', default='1', strip=True))
            strategy_mode = self.get_argument('strategy_mode', default=STRATEGY_MOMENTUM_THREE_LINE, strip=True)
            if strategy_mode not in (STRATEGY_BASIC, STRATEGY_MOMENTUM_THREE_LINE, STRATEGY_CHEN_XIAOQUN):
                strategy_mode = STRATEGY_MOMENTUM_THREE_LINE
            use_win_rate_filter = self.get_argument('use_win_rate_filter', default='true', strip=True).lower() == 'true'
            use_ai_signal = self.get_argument('use_ai_signal', default='false', strip=True).lower() == 'true'
            ai_signal_weight = float(self.get_argument('ai_signal_weight', default='0.15', strip=True))

            if not code:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '缺少参数 code',
                }, ensure_ascii=False))
                return

            signal_threshold = max(1, min(signal_threshold, 4))
            ai_signal_weight = max(0.10, min(0.20, ai_signal_weight))

            buy_points, sell_points = get_signal_points(
                code=code,
                start_date=start_date,
                end_date=end_date,
                signal_threshold=signal_threshold,
                strategy_mode=strategy_mode,
                use_fetcher=True,
                use_win_rate_filter=use_win_rate_filter,
                use_ai_signal=use_ai_signal,
                ai_signal_weight=ai_signal_weight,
            )
            self.write(json.dumps({
                'status': 'ok',
                'data': {
                    'buyPoints': buy_points,
                    'sellPoints': sell_points,
                },
            }, ensure_ascii=False, default=str))
        except Exception as e:
            logger.exception("信号点请求失败: %s", e)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e),
            }, ensure_ascii=False))
