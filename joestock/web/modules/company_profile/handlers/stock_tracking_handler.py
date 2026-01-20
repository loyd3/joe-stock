#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
股票追踪 Handler
提供股票追踪的增删改查和分析功能
"""

from abc import ABC
from tornado import gen
import tornado.escape
import logging
import json
from decimal import Decimal
from typing import Optional, Dict, Any, List
from datetime import date, datetime, timedelta

import joestock.web.base as webBase
import joestock.lib.database as mdb


class MyEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，处理日期和 Decimal 类型"""
    def default(self, obj):
        if isinstance(obj, (date, datetime)):
            return obj.strftime("%Y-%m-%d %H:%M:%S" if isinstance(obj, datetime) else "%Y-%m-%d")
        elif isinstance(obj, Decimal):
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)


def get_user_id_from_session(handler):
    """从session获取用户ID"""
    try:
        from joestock.web.user_utils import get_user_id_from_session
        return get_user_id_from_session(handler)
    except ImportError:
        # 如果导入失败，使用备用方法
        try:
            session_token = handler.get_cookie('session_token')
            if not session_token:
                return None
            
            import pymysql
            import joestock.lib.database as mdb
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            try:
                cursor = db.cursor(pymysql.cursors.DictCursor)
                cursor.execute(
                    "SELECT user_id FROM user_session WHERE session_token = %s AND expires_at > NOW()",
                    (session_token,)
                )
                result = cursor.fetchone()
                cursor.close()
                if result:
                    return result['user_id']
            finally:
                db.close()
        except Exception as e:
            logging.error(f"获取用户会话失败: {e}")
    return None


class StockTrackingHandler(webBase.BaseHandler, ABC):
    """股票追踪 Handler - 管理追踪股票列表"""
    
    @gen.coroutine
    def get(self):
        """获取追踪股票列表"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                self.set_status(401)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '请先登录'
                }, ensure_ascii=False, cls=MyEncoder))
                return
            
            db = mdb.DB()
            
            # 获取查询参数
            code = self.get_argument("code", default=None, strip=False)
            is_active = self.get_argument("is_active", default=None, strip=False)
            include_positions = self.get_argument("include_positions", default="false", strip=False).lower() == "true"
            
            # 构建查询
            if code:
                sql = "SELECT * FROM stock_tracking WHERE user_id = %s AND code = %s"
                params = (user_id, code)
            else:
                sql = "SELECT * FROM stock_tracking WHERE user_id = %s"
                params = (user_id,)
                if is_active is not None:
                    sql += " AND is_active = %s"
                    params = params + (int(is_active),)
                sql += " ORDER BY priority DESC, created_at DESC"
            
            result = db.query(sql, *params)
            
            # 如果请求包含持仓信息，从持仓表获取
            if include_positions and result:
                codes = [r['code'] for r in result]
                if codes:
                    placeholders = ','.join(['%s'] * len(codes))
                    position_sql = f"""
                        SELECT code, name, amount, cost_price, current_price, 
                               profit_loss, profit_loss_ratio
                        FROM auto_trade_positions 
                        WHERE user_id = %s AND code IN ({placeholders}) AND amount > 0
                    """
                    positions = db.query(position_sql, user_id, *codes)
                    position_dict = {p['code']: p for p in (positions or [])}
                    
                    for item in result:
                        item['position'] = position_dict.get(item['code'])
            
            self.write(json.dumps({
                'status': 'success',
                'data': result or []
            }, ensure_ascii=False, cls=MyEncoder))
            
        except Exception as e:
            logging.error(f"StockTrackingHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """添加追踪股票"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                self.set_status(401)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '请先登录'
                }, ensure_ascii=False))
                return
            
            # 解析请求体
            data = json.loads(self.request.body.decode('utf-8'))
            code = data.get('code', '').strip()
            name = data.get('name', '').strip()
            market_type = data.get('market_type', 'A股')
            tracking_type = data.get('tracking_type', 'manual')
            notes = data.get('notes', '')
            priority = data.get('priority', 0)
            
            if not code:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            # 检查是否已存在
            check_sql = "SELECT id FROM stock_tracking WHERE user_id = %s AND code = %s"
            existing = db.query(check_sql, user_id, code)
            
            if existing and len(existing) > 0:
                # 更新现有记录
                update_sql = """
                    UPDATE stock_tracking 
                    SET name = %s, market_type = %s, tracking_type = %s, 
                        notes = %s, priority = %s, is_active = 1,
                        updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql, name, market_type, tracking_type, notes, priority, existing[0]['id'])
                tracking_id = existing[0]['id']
            else:
                # 插入新记录
                insert_sql = """
                    INSERT INTO stock_tracking 
                    (user_id, code, name, market_type, tracking_type, notes, priority, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
                """
                db.execute(insert_sql, user_id, code, name, market_type, tracking_type, notes, priority)
                tracking_id = db.lastrowid
            
            # 返回结果
            result_sql = "SELECT * FROM stock_tracking WHERE id = %s"
            result = db.query(result_sql, tracking_id)
            
            self.write(json.dumps({
                'status': 'success',
                'data': result[0] if result else None,
                'message': '添加成功'
            }, ensure_ascii=False, cls=MyEncoder))
            
        except Exception as e:
            logging.error(f"StockTrackingHandler.post处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def put(self):
        """更新追踪股票"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                self.set_status(401)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '请先登录'
                }, ensure_ascii=False))
                return
            
            # 解析请求体
            data = json.loads(self.request.body.decode('utf-8'))
            tracking_id = data.get('id')
            
            if not tracking_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '追踪ID不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            # 构建更新字段
            update_fields = []
            params = []
            
            if 'name' in data:
                update_fields.append("name = %s")
                params.append(data['name'])
            if 'market_type' in data:
                update_fields.append("market_type = %s")
                params.append(data['market_type'])
            if 'tracking_type' in data:
                update_fields.append("tracking_type = %s")
                params.append(data['tracking_type'])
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
                    'status': 'error',
                    'message': '没有要更新的字段'
                }, ensure_ascii=False))
                return
            
            update_fields.append("updated_at = NOW()")
            params.append(tracking_id)
            params.append(user_id)
            
            update_sql = f"""
                UPDATE stock_tracking 
                SET {', '.join(update_fields)}
                WHERE id = %s AND user_id = %s
            """
            db.execute(update_sql, *params)
            
            # 返回更新后的记录
            result_sql = "SELECT * FROM stock_tracking WHERE id = %s AND user_id = %s"
            result = db.query(result_sql, tracking_id, user_id)
            
            self.write(json.dumps({
                'status': 'success',
                'data': result[0] if result else None,
                'message': '更新成功'
            }, ensure_ascii=False, cls=MyEncoder))
            
        except Exception as e:
            logging.error(f"StockTrackingHandler.put处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def delete(self):
        """删除追踪股票"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                self.set_status(401)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '请先登录'
                }, ensure_ascii=False))
                return
            
            tracking_id = self.get_argument("id", default=None, strip=False)
            code = self.get_argument("code", default=None, strip=False)
            
            if not tracking_id and not code:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '追踪ID或股票代码不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            if tracking_id:
                delete_sql = "DELETE FROM stock_tracking WHERE id = %s AND user_id = %s"
                db.execute(delete_sql, tracking_id, user_id)
            else:
                delete_sql = "DELETE FROM stock_tracking WHERE code = %s AND user_id = %s"
                db.execute(delete_sql, code, user_id)
            
            self.write(json.dumps({
                'status': 'success',
                'message': '删除成功'
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockTrackingHandler.delete处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))


class StockTrackingAnalysisHandler(webBase.BaseHandler, ABC):
    """股票追踪分析 Handler - 获取分析结果和触发分析"""
    
    @gen.coroutine
    def get(self):
        """获取分析结果"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                self.set_status(401)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '请先登录'
                }, ensure_ascii=False, cls=MyEncoder))
                return
            
            db = mdb.DB()
            
            # 获取查询参数
            tracking_id = self.get_argument("tracking_id", default=None, strip=False)
            code = self.get_argument("code", default=None, strip=False)
            analysis_date = self.get_argument("analysis_date", default=None, strip=False)
            limit = int(self.get_argument("limit", default="10", strip=False))
            
            # 构建查询
            sql = """
                SELECT a.*, t.name as stock_name, t.market_type
                FROM stock_tracking_analysis a
                LEFT JOIN stock_tracking t ON a.tracking_id = t.id
                WHERE a.user_id = %s
            """
            params = [user_id]
            
            if tracking_id:
                sql += " AND a.tracking_id = %s"
                params.append(tracking_id)
            if code:
                sql += " AND a.code = %s"
                params.append(code)
            if analysis_date:
                sql += " AND a.analysis_date = %s"
                params.append(analysis_date)
            
            sql += " ORDER BY a.analysis_date DESC, a.created_at DESC LIMIT %s"
            params.append(limit)
            
            result = db.query(sql, *params)
            
            self.write(json.dumps({
                'status': 'success',
                'data': result or []
            }, ensure_ascii=False, cls=MyEncoder))
            
        except Exception as e:
            logging.error(f"StockTrackingAnalysisHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """触发分析"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                self.set_status(401)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '请先登录'
                }, ensure_ascii=False))
                return
            
            # 解析请求体
            data = json.loads(self.request.body.decode('utf-8'))
            tracking_id = data.get('tracking_id')
            code = data.get('code')
            analysis_date = data.get('analysis_date', date.today().strftime('%Y-%m-%d'))
            
            if not tracking_id and not code:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '追踪ID或股票代码不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            # 获取追踪信息
            if tracking_id:
                tracking_sql = "SELECT * FROM stock_tracking WHERE id = %s AND user_id = %s"
                tracking = db.query(tracking_sql, tracking_id, user_id)
            else:
                tracking_sql = "SELECT * FROM stock_tracking WHERE code = %s AND user_id = %s"
                tracking = db.query(tracking_sql, code, user_id)
            
            if not tracking or len(tracking) == 0:
                self.set_status(404)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '未找到追踪记录'
                }, ensure_ascii=False))
                return
            
            tracking_info = tracking[0]
            stock_code = tracking_info['code']
            stock_name = tracking_info.get('name', '')
            market_type = tracking_info.get('market_type', 'A股')
            
            # 检查是否已有今日分析
            check_sql = """
                SELECT id FROM stock_tracking_analysis 
                WHERE tracking_id = %s AND analysis_date = %s
            """
            existing = db.query(check_sql, tracking_id, analysis_date)
            
            if existing and len(existing) > 0:
                analysis_id = existing[0]['id']
                # 更新状态为pending
                update_sql = """
                    UPDATE stock_tracking_analysis 
                    SET analysis_status = 'pending', updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql, analysis_id)
            else:
                # 创建新的分析记录
                insert_sql = """
                    INSERT INTO stock_tracking_analysis 
                    (tracking_id, user_id, code, name, analysis_date, analysis_status)
                    VALUES (%s, %s, %s, %s, %s, 'pending')
                """
                db.execute(insert_sql, tracking_id, user_id, stock_code, stock_name, analysis_date)
                analysis_id = db.lastrowid
            
            # 在后台线程中执行分析
            from concurrent.futures import ThreadPoolExecutor
            
            executor = ThreadPoolExecutor(max_workers=1)
            
            def run_analysis():
                db_local = None
                try:
                    # 更新状态为running
                    db_local = mdb.DB()
                    update_sql = """
                        UPDATE stock_tracking_analysis 
                        SET analysis_status = 'running', updated_at = NOW()
                        WHERE id = %s
                    """
                    db_local.execute(update_sql, analysis_id)
                    
                    # 调用AI分析服务
                    analysis_result = self._run_ai_analysis(
                        stock_code, stock_name, market_type, analysis_date
                    )
                    
                    # 保存分析结果
                    if analysis_result and analysis_result.get('status') == 'success':
                        decision = analysis_result.get('decision', {})
                        reports = analysis_result.get('reports', {})
                        
                        # 提取买点卖点信息
                        action = decision.get('action', '持有')
                        buy_signal = 1 if action in ['买入', 'buy'] else 0
                        sell_signal = 1 if action in ['卖出', 'sell'] else 0
                        hold_signal = 1 if action in ['持有', 'hold'] else 0
                        
                        update_sql = """
                            UPDATE stock_tracking_analysis 
                            SET current_price = %s,
                                buy_signal = %s, sell_signal = %s, hold_signal = %s,
                                buy_price = %s, sell_price = %s, target_price = %s, stop_loss_price = %s,
                                confidence = %s, risk_level = %s, decision = %s,
                                reasoning = %s, market_report = %s, fundamentals_report = %s,
                                sentiment_report = %s, news_report = %s,
                                full_analysis = %s, analysis_status = 'completed',
                                updated_at = NOW()
                            WHERE id = %s
                        """
                        db_local.execute(
                            update_sql,
                            decision.get('current_price'),
                            buy_signal, sell_signal, hold_signal,
                            decision.get('buy_price'), decision.get('sell_price'),
                            decision.get('target_price'), decision.get('stop_loss_price'),
                            decision.get('confidence'), decision.get('risk_level'),
                            action,
                            decision.get('reasoning'),
                            reports.get('market_report', ''),
                            reports.get('fundamentals_report', ''),
                            reports.get('sentiment_report', ''),
                            reports.get('news_report', ''),
                            json.dumps(analysis_result, ensure_ascii=False),
                            analysis_id
                        )
                        
                        # 更新追踪表的最后分析日期
                        update_tracking_sql = """
                            UPDATE stock_tracking 
                            SET last_analysis_date = %s, updated_at = NOW()
                            WHERE id = %s
                        """
                        db_local.execute(update_tracking_sql, analysis_date, tracking_id)
                    else:
                        # 分析失败
                        error_msg = analysis_result.get('message', '分析失败') if analysis_result else '分析失败'
                        update_sql = """
                            UPDATE stock_tracking_analysis 
                            SET analysis_status = 'failed', error_message = %s, updated_at = NOW()
                            WHERE id = %s
                        """
                        db_local.execute(update_sql, error_msg, analysis_id)
                    
                except Exception as e:
                    logging.error(f"分析执行失败: {e}", exc_info=True)
                    if db_local is None:
                        db_local = mdb.DB()
                    update_sql = """
                        UPDATE stock_tracking_analysis 
                        SET analysis_status = 'failed', error_message = %s, updated_at = NOW()
                        WHERE id = %s
                    """
                    db_local.execute(update_sql, str(e), analysis_id)
            
            # 异步执行分析（不等待完成）
            executor.submit(run_analysis)
            
            self.write(json.dumps({
                'status': 'success',
                'message': '分析任务已启动',
                'analysis_id': analysis_id
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockTrackingAnalysisHandler.post处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    def _run_ai_analysis(self, code: str, name: str, market_type: str, analysis_date: str) -> Dict[str, Any]:
        """调用AI分析服务"""
        try:
            # 导入AI分析相关模块
            from joestock.aianalysis.core.workflow.graph import AnalysisWorkflow
            from joestock.aianalysis.core.workflow.config import AnalysisConfig
            
            # 创建配置
            config = AnalysisConfig(
                llm_provider="deepseek",
                research_depth=2,  # 标准分析
                analysts=["market", "fundamentals", "news", "social"]
            )
            
            # 创建分析图
            graph = AnalysisWorkflow(analysts=config.analysts, config=config, debug=False)
            
            # 构建初始状态
            initial_state = {
                'company_of_interest': code,
                'trade_date': analysis_date,
            }
            
            # 执行分析
            result = graph.invoke(initial_state)
            
            # 格式化结果
            decision = result.get('final_decision', {})
            reports = {
                'market_report': result.get('market_report', ''),
                'fundamentals_report': result.get('fundamentals_report', ''),
                'sentiment_report': result.get('sentiment_report', ''),
                'news_report': result.get('news_report', '')
            }
            
            # 提取买点卖点
            action = decision.get('action', '持有')
            if isinstance(action, str):
                if '买入' in action or 'buy' in action.lower():
                    action = '买入'
                elif '卖出' in action or 'sell' in action.lower():
                    action = '卖出'
                else:
                    action = '持有'
            
            formatted_result = {
                'status': 'success',
                'code': code,
                'name': name,
                'date': analysis_date,
                'decision': {
                    'action': action,
                    'confidence': decision.get('confidence', 0.5),
                    'risk_level': decision.get('risk_level', 'medium'),
                    'current_price': decision.get('current_price'),
                    'buy_price': decision.get('buy_price'),
                    'sell_price': decision.get('sell_price'),
                    'target_price': decision.get('target_price'),
                    'stop_loss_price': decision.get('stop_loss_price'),
                    'reasoning': decision.get('reasoning', '')
                },
                'reports': reports
            }
            
            return formatted_result
            
        except Exception as e:
            logging.error(f"AI分析调用失败: {e}", exc_info=True)
            return {
                'status': 'error',
                'message': str(e)
            }
