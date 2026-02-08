#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
股票追踪功能 Handler
提供股票追踪的增删改查和分析功能
"""

from abc import ABC
from tornado import gen


from tornado.httpclient import AsyncHTTPClient
from tornado.ioloop import IOLoop
from urllib.parse import urlencode
import logging
import json
import tornado.escape
from datetime import datetime, date, timedelta
import joestock.web.base as webBase
from joestock.web.user_utils import get_user_id_from_session

__author__ = 'joe'
__date__ = '2025/01/23'


class StockTrackingHandler(webBase.BaseHandler, ABC):
    """股票追踪 Handler - 管理股票追踪记录"""
    
    @gen.coroutine
    def get(self):
        """获取追踪列表"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            code = self.get_argument("code", default=None, strip=False)
            is_active = self.get_argument("is_active", default=None, strip=False)
            
            # 构建查询条件
            where_parts = []
            params = []
            
            if user_id:
                where_parts.append("user_id = %s")
                params.append(user_id)
            else:
                where_parts.append("user_id IS NULL")
            
            if code:
                where_parts.append("code = %s")
                params.append(code)
            
            if is_active is not None:
                where_parts.append("is_active = %s")
                params.append(int(is_active))
            
            where_clause = " AND ".join(where_parts) if where_parts else "1=1"
            
            # 查询追踪记录
            sql = f"""
                SELECT t.*, 
                       s.name as stock_name,
                       s.new_price as current_price,
                       s.change_rate,
                       s.date as latest_date
                FROM stock_tracking t
                LEFT JOIN (
                    SELECT code, name, new_price, change_rate, date
                    FROM cn_stock_spot s1
                    WHERE s1.date = (
                        SELECT MAX(date) FROM cn_stock_spot WHERE code = s1.code
                    )
                ) s ON t.code = s.code
                WHERE {where_clause}
                ORDER BY t.priority DESC, t.created_at DESC
            """
            
            tracking_list = self.db.query(sql, *params) if params else self.db.query(sql)
            
            if tracking_list is None:
                tracking_list = []
            
            # 获取每个追踪的最新分析结果
            result = []
            for track in tracking_list:
                track_id = track.get('id')
                track_code = track.get('code')
                
                # 获取最新分析结果：优先 stock_tracking_analysis，若无则从 cn_stock_ai_analysis 补全
                analysis_sql = """
                    SELECT * FROM stock_tracking_analysis
                    WHERE tracking_id = %s
                    ORDER BY analysis_date DESC, created_at DESC
                    LIMIT 1
                """
                analysis = self.db.query(analysis_sql, track_id)
                if (not analysis or len(analysis) == 0) and track_code:
                    # 从 cn_stock_ai_analysis 获取该股票最新分析（AI分析页直接分析的结果）
                    ai_sql = """
                        SELECT date, decision_action, decision_confidence, decision_reasoning,
                               decision_target_price, decision_risk_score, market_report,
                               fundamentals_report, sentiment_report, news_report, updated_at
                        FROM cn_stock_ai_analysis
                        WHERE code = %s
                        ORDER BY date DESC, updated_at DESC
                        LIMIT 1
                    """
                    ai_rows = self.db.query(ai_sql, track_code)
                    if ai_rows and len(ai_rows) > 0:
                        r = ai_rows[0]
                        action = r.get('decision_action') or ''
                        rs = r.get('decision_risk_score')
                        risk_level = 'high' if rs and float(rs) > 0.6 else ('medium' if rs and float(rs) > 0.3 else 'low') if rs is not None else 'medium'
                        analysis = [{
                            'analysis_date': r.get('date'),
                            'current_price': None,
                            'buy_signal': 1 if action == '买入' else 0,
                            'sell_signal': 1 if action == '卖出' else 0,
                            'hold_signal': 1 if action == '持有' else 0,
                            'confidence': float(r.get('decision_confidence', 0)) if r.get('decision_confidence') is not None else None,
                            'risk_level': risk_level,
                            'decision': action,
                            'reasoning': r.get('decision_reasoning', ''),
                        }]
                
                track_info = {
                    'id': track_id,
                    'code': track_code,
                    'name': track.get('name') or track.get('stock_name', ''),
                    'market_type': track.get('market_type', 'A股'),
                    'tracking_type': track.get('tracking_type', 'manual'),
                    'is_active': bool(track.get('is_active', 1)),
                    'priority': track.get('priority', 0),
                    'notes': track.get('notes', ''),
                    'last_analysis_date': str(track.get('last_analysis_date')) if track.get('last_analysis_date') else None,
                    'next_analysis_date': str(track.get('next_analysis_date')) if track.get('next_analysis_date') else None,
                    'created_at': str(track.get('created_at')) if track.get('created_at') else None,
                    'current_price': float(track.get('current_price', 0)) if track.get('current_price') else None,
                    'change_rate': float(track.get('change_rate', 0)) if track.get('change_rate') else None,
                    'latest_date': str(track.get('latest_date')) if track.get('latest_date') else None,
                    'has_analysis': False,
                    'latest_analysis': None
                }
                
                if analysis and len(analysis) > 0:
                    analysis_data = analysis[0]
                    track_info['has_analysis'] = True
                    track_info['latest_analysis'] = {
                        'id': analysis_data.get('id'),
                        'analysis_date': str(analysis_data.get('analysis_date')) if analysis_data.get('analysis_date') else None,
                        'current_price': float(analysis_data.get('current_price', 0)) if analysis_data.get('current_price') else None,
                        'buy_signal': bool(analysis_data.get('buy_signal', 0)),
                        'sell_signal': bool(analysis_data.get('sell_signal', 0)),
                        'hold_signal': bool(analysis_data.get('hold_signal', 0)),
                        'buy_price': float(analysis_data.get('buy_price', 0)) if analysis_data.get('buy_price') else None,
                        'sell_price': float(analysis_data.get('sell_price', 0)) if analysis_data.get('sell_price') else None,
                        'target_price': float(analysis_data.get('target_price', 0)) if analysis_data.get('target_price') else None,
                        'stop_loss_price': float(analysis_data.get('stop_loss_price', 0)) if analysis_data.get('stop_loss_price') else None,
                        'confidence': float(analysis_data.get('confidence', 0)) if analysis_data.get('confidence') else None,
                        'risk_level': analysis_data.get('risk_level', ''),
                        'decision': analysis_data.get('decision', ''),
                        'reasoning': analysis_data.get('reasoning', ''),
                        'created_at': str(analysis_data.get('created_at')) if analysis_data.get('created_at') else None
                    }
                
                result.append(track_info)
            
            response = {
                "status": "success",
                "data": result,
                "total": len(result)
            }
            self.write(json.dumps(response, ensure_ascii=False, default=str))
            
        except Exception as e:
            logging.error(f"获取追踪列表失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": f"获取追踪列表失败: {str(e)}"
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """添加或更新追踪记录"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            data = tornado.escape.json_decode(self.request.body)
            
            code = data.get('code')
            if not code:
                self.set_status(400)
                self.write(json.dumps({
                    "status": "error",
                    "message": "股票代码不能为空"
                }, ensure_ascii=False))
                return
            
            name = data.get('name', '')
            market_type = data.get('market_type', 'A股')
            tracking_type = data.get('tracking_type', 'manual')
            is_active = data.get('is_active', True)
            priority = data.get('priority', 0)
            notes = data.get('notes', '')
            
            # 检查是否已存在
            check_sql = """
                SELECT id FROM stock_tracking
                WHERE code = %s AND (user_id = %s OR (user_id IS NULL AND %s IS NULL))
            """
            existing = self.db.query(check_sql, code, user_id, user_id)
            
            if existing and len(existing) > 0:
                # 更新现有记录
                track_id = existing[0].get('id')
                update_sql = """
                    UPDATE stock_tracking
                    SET name = %s, market_type = %s, tracking_type = %s,
                        is_active = %s, priority = %s, notes = %s,
                        updated_at = NOW()
                    WHERE id = %s
                """
                self.db.execute(update_sql, name, market_type, tracking_type,
                               int(is_active), priority, notes, track_id)
                message = "追踪记录已更新"
            else:
                # 创建新记录
                insert_sql = """
                    INSERT INTO stock_tracking
                    (user_id, code, name, market_type, tracking_type, is_active, priority, notes, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                """
                self.db.execute(insert_sql, user_id, code, name, market_type, tracking_type,
                               int(is_active), priority, notes)
                message = "追踪记录已创建"
            
            self.write(json.dumps({
                "status": "success",
                "message": message
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"添加/更新追踪记录失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": f"操作失败: {str(e)}"
            }, ensure_ascii=False))
    
    @gen.coroutine
    def put(self):
        """更新追踪记录"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            data = tornado.escape.json_decode(self.request.body)
            
            track_id = data.get('id')
            code = data.get('code')
            
            if not track_id and not code:
                self.set_status(400)
                self.write(json.dumps({
                    "status": "error",
                    "message": "追踪ID或股票代码不能为空"
                }, ensure_ascii=False))
                return
            
            # 构建更新字段
            update_fields = []
            params = []
            
            if 'name' in data:
                update_fields.append("name = %s")
                params.append(data['name'])
            if 'is_active' in data:
                update_fields.append("is_active = %s")
                params.append(int(data['is_active']))
            if 'priority' in data:
                update_fields.append("priority = %s")
                params.append(data['priority'])
            if 'notes' in data:
                update_fields.append("notes = %s")
                params.append(data['notes'])
            
            if not update_fields:
                self.set_status(400)
                self.write(json.dumps({
                    "status": "error",
                    "message": "没有需要更新的字段"
                }, ensure_ascii=False))
                return
            
            update_fields.append("updated_at = NOW()")
            
            # 构建WHERE条件
            where_clause = "id = %s" if track_id else "code = %s AND (user_id = %s OR (user_id IS NULL AND %s IS NULL))"
            where_params = [track_id] if track_id else [code, user_id, user_id]
            
            params.extend(where_params)
            
            update_sql = f"""
                UPDATE stock_tracking
                SET {', '.join(update_fields)}
                WHERE {where_clause}
            """
            
            self.db.execute(update_sql, *params)
            
            self.write(json.dumps({
                "status": "success",
                "message": "追踪记录已更新"
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"更新追踪记录失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": f"更新失败: {str(e)}"
            }, ensure_ascii=False))
    
    @gen.coroutine
    def delete(self):
        """删除追踪记录"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            track_id = self.get_argument("id", default=None, strip=False)
            code = self.get_argument("code", default=None, strip=False)
            
            if not track_id and not code:
                self.set_status(400)
                self.write(json.dumps({
                    "status": "error",
                    "message": "追踪ID或股票代码不能为空"
                }, ensure_ascii=False))
                return
            
            if track_id:
                delete_sql = "DELETE FROM stock_tracking WHERE id = %s"
                self.db.execute(delete_sql, track_id)
            else:
                delete_sql = """
                    DELETE FROM stock_tracking
                    WHERE code = %s AND (user_id = %s OR (user_id IS NULL AND %s IS NULL))
                """
                self.db.execute(delete_sql, code, user_id, user_id)
            
            self.write(json.dumps({
                "status": "success",
                "message": "追踪记录已删除"
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"删除追踪记录失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": f"删除失败: {str(e)}"
            }, ensure_ascii=False))


class StockTrackingAnalysisHandler(webBase.BaseHandler, ABC):
    """股票追踪分析 Handler - 获取和管理分析结果"""
    
    @gen.coroutine
    def get(self):
        """获取分析结果"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            tracking_id = self.get_argument("tracking_id", default=None, strip=False)
            code = self.get_argument("code", default=None, strip=False)
            analysis_date = self.get_argument("analysis_date", default=None, strip=False)
            limit = int(self.get_argument("limit", default="10", strip=False) or 10)
            
            # 构建查询条件
            where_parts = []
            params = []
            
            if tracking_id:
                where_parts.append("tracking_id = %s")
                params.append(tracking_id)
            
            if code:
                where_parts.append("code = %s")
                params.append(code)
            
            if analysis_date:
                where_parts.append("analysis_date = %s")
                params.append(analysis_date)
            
            if user_id:
                where_parts.append("(user_id = %s OR user_id IS NULL)")
                params.append(user_id)
            
            where_clause = " AND ".join(where_parts) if where_parts else "1=1"
            
            sql = f"""
                SELECT * FROM stock_tracking_analysis
                WHERE {where_clause}
                ORDER BY analysis_date DESC, created_at DESC
                LIMIT %s
            """
            params.append(limit)
            
            analysis_list = self.db.query(sql, *params)
            
            if analysis_list is None:
                analysis_list = []
            
            # 若按 code 查询且结果较少，从 cn_stock_ai_analysis 补全（合并 AI 分析页直接分析的历史记录）
            seen_dates = {str(a.get('analysis_date'))[:10] for a in analysis_list if a.get('analysis_date')}
            if code and limit > len(analysis_list):
                try:
                    ai_sql = """
                        SELECT code, name, date, decision_action, decision_confidence, decision_reasoning,
                               decision_target_price, decision_risk_score, market_report,
                               fundamentals_report, sentiment_report, news_report, updated_at
                        FROM cn_stock_ai_analysis
                        WHERE code = %s
                        ORDER BY date DESC, updated_at DESC
                        LIMIT %s
                    """
                    ai_params = [code, limit]
                    ai_rows = self.db.query(ai_sql, *ai_params)
                    if ai_rows:
                        for r in ai_rows:
                            d = str(r.get('date'))[:10] if r.get('date') else None
                            if d and d not in seen_dates:
                                seen_dates.add(d)
                                action = r.get('decision_action') or ''
                                rs = r.get('decision_risk_score')
                                risk_level = 'high' if rs is not None and float(rs) > 0.6 else ('medium' if rs is not None and float(rs) > 0.3 else 'low') if rs is not None else 'medium'
                                analysis_list.append({
                                    'id': None,
                                    'tracking_id': None,
                                    'code': r.get('code'),
                                    'name': r.get('name', ''),
                                    'analysis_date': r.get('date'),
                                    'current_price': None,
                                    'buy_signal': 1 if action == '买入' else 0,
                                    'sell_signal': 1 if action == '卖出' else 0,
                                    'hold_signal': 1 if action == '持有' else 0,
                                    'confidence': float(r.get('decision_confidence', 0)) if r.get('decision_confidence') is not None else None,
                                    'risk_level': risk_level,
                                    'decision': action,
                                    'reasoning': r.get('decision_reasoning', ''),
                                    'market_report': r.get('market_report'),
                                    'fundamentals_report': r.get('fundamentals_report'),
                                    'sentiment_report': r.get('sentiment_report'),
                                    'news_report': r.get('news_report'),
                                    'created_at': r.get('updated_at'),
                                })
                        # 按日期重新排序
                        analysis_list.sort(key=lambda x: (x.get('analysis_date') or '', x.get('created_at') or ''), reverse=True)
                        analysis_list = analysis_list[:limit]
                except Exception as e:
                    logging.warning(f"从 cn_stock_ai_analysis 补全分析记录失败: {e}")
            
            # 格式化结果
            result = []
            for analysis in analysis_list:
                result.append({
                    'id': analysis.get('id'),
                    'tracking_id': analysis.get('tracking_id'),
                    'code': analysis.get('code'),
                    'name': analysis.get('name', ''),
                    'analysis_date': str(analysis.get('analysis_date')) if analysis.get('analysis_date') else None,
                    'current_price': float(analysis.get('current_price', 0)) if analysis.get('current_price') else None,
                    'buy_signal': bool(analysis.get('buy_signal', 0)),
                    'sell_signal': bool(analysis.get('sell_signal', 0)),
                    'hold_signal': bool(analysis.get('hold_signal', 0)),
                    'buy_price': float(analysis.get('buy_price', 0)) if analysis.get('buy_price') else None,
                    'sell_price': float(analysis.get('sell_price', 0)) if analysis.get('sell_price') else None,
                    'target_price': float(analysis.get('target_price', 0)) if analysis.get('target_price') else None,
                    'stop_loss_price': float(analysis.get('stop_loss_price', 0)) if analysis.get('stop_loss_price') else None,
                    'confidence': float(analysis.get('confidence', 0)) if analysis.get('confidence') else None,
                    'risk_level': analysis.get('risk_level', ''),
                    'decision': analysis.get('decision', ''),
                    'reasoning': analysis.get('reasoning', ''),
                    'market_report': analysis.get('market_report', ''),
                    'fundamentals_report': analysis.get('fundamentals_report', ''),
                    'sentiment_report': analysis.get('sentiment_report', ''),
                    'news_report': analysis.get('news_report', ''),
                    'created_at': str(analysis.get('created_at')) if analysis.get('created_at') else None
                })
            
            response = {
                "status": "success",
                "data": result,
                "total": len(result)
            }
            self.write(json.dumps(response, ensure_ascii=False, default=str))
            
        except Exception as e:
            logging.error(f"获取分析结果失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": f"获取分析结果失败: {str(e)}"
            }, ensure_ascii=False))


def _trigger_one_tracking_analysis(base_url, code, name, market_type):
    """后台触发单只股票的 AI 分析（分析完成后会自动同步到 stock_tracking_analysis）。"""
    today = datetime.now().strftime('%Y-%m-%d')
    url = base_url.rstrip('/') + '/joestock/api/ai/analysis?' + urlencode({
        'code': code,
        'date': today,
        'name': name or '',
        'market_type': market_type or 'A股',
        'research_depth': '1',  # 每日分析用快速深度
    })
    try:
        client = AsyncHTTPClient()
        client.fetch(url, method='GET', request_timeout=300, callback=lambda r: None)
    except Exception as e:
        logging.warning(f"触发追踪分析失败 code={code}: {e}")


class StockTrackingTriggerAnalysisHandler(webBase.BaseHandler, ABC):
    """触发单只股票追踪的 AI 分析（若今日尚未分析则后台执行，立即返回）。"""

    @gen.coroutine
    def post(self):
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            body = self.request.body or b'{}'
            data = tornado.escape.json_decode(body.decode('utf-8') if isinstance(body, bytes) else body)
            code = data.get('code')
            if not code:
                self.set_status(400)
                self.write(json.dumps({
                    "status": "error",
                    "message": "股票代码不能为空"
                }, ensure_ascii=False))
                return

            tracking_id = data.get('tracking_id')
            name = data.get('name', '')
            market_type = data.get('market_type', 'A股')

            # 获取或查找追踪记录
            if tracking_id:
                row = self.db.get(
                    "SELECT id, code, name, market_type FROM stock_tracking WHERE id = %s", tracking_id
                )
            else:
                row = self.db.get(
                    "SELECT id, code, name, market_type FROM stock_tracking WHERE code = %s AND (user_id = %s OR (user_id IS NULL AND %s IS NULL))",
                    code, user_id, user_id
                )

            if not row:
                self.write(json.dumps({
                    "status": "success",
                    "message": "该股票未在追踪列表中，跳过自动分析",
                    "triggered": False
                }, ensure_ascii=False))
                return

            today_str = date.today().strftime('%Y-%m-%d')
            existing = self.db.get(
                "SELECT 1 FROM stock_tracking_analysis WHERE tracking_id = %s AND analysis_date = %s",
                row.get('id'), today_str
            )
            if existing:
                self.write(json.dumps({
                    "status": "success",
                    "message": "今日已有分析结果",
                    "triggered": False
                }, ensure_ascii=False))
                return

            name = name or row.get('name', '')
            market_type = market_type or row.get('market_type', 'A股')
            base_url = self.request.protocol + "://" + self.request.host
            IOLoop.current().add_callback(
                _trigger_one_tracking_analysis,
                base_url, code, name, market_type
            )
            self.write(json.dumps({
                "status": "success",
                "message": "已提交 AI 分析，结果将自动写入追踪分析",
                "triggered": True
            }, ensure_ascii=False))
        except Exception as e:
            logging.error(f"触发单只追踪分析失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": str(e)
            }, ensure_ascii=False))


class StockTrackingDailyAnalysisHandler(webBase.BaseHandler, ABC):
    """每日自动分析：为所有激活的追踪股票触发 AI 分析（可被定时任务调用）。"""

    @gen.coroutine
    def post(self):
        """提交所有激活追踪的每日分析任务（后台异步执行，立即返回）。"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            sql = "SELECT id, code, name, market_type FROM stock_tracking WHERE is_active = 1"
            trackings = self.db.query(sql)
            if not trackings:
                self.write(json.dumps({
                    "status": "success",
                    "message": "暂无激活的追踪股票",
                    "count": 0
                }, ensure_ascii=False))
                return
            base_url = self.request.protocol + "://" + self.request.host
            for t in trackings:
                IOLoop.current().add_callback(
                    _trigger_one_tracking_analysis,
                    base_url,
                    t.get('code'),
                    t.get('name'),
                    t.get('market_type') or 'A股',
                )
            self.write(json.dumps({
                "status": "success",
                "message": f"已提交 {len(trackings)} 只股票进行每日 AI 分析，结果将自动写入追踪分析",
                "count": len(trackings)
            }, ensure_ascii=False))
        except Exception as e:
            logging.error(f"每日追踪分析提交失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                "status": "error",
                "message": str(e)
            }, ensure_ascii=False))
