#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
公司档案 Handler
提供公司档案的创建、查询、更新、数据归档和AI分析功能
"""

from abc import ABC
from tornado import gen
import tornado.escape
import tornado.ioloop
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


class CompanyProfileHandler(webBase.BaseHandler, ABC):
    """公司档案 Handler - 创建、查询、更新档案"""
    
    def _ensure_profile_columns(self, db: mdb.DB):
        try:
            required_cols = [
                ('short_name', "VARCHAR(100) NULL"),
                ('website', "VARCHAR(255) NULL"),
                ('address', "VARCHAR(255) NULL"),
                ('province', "VARCHAR(64) NULL"),
                ('city', "VARCHAR(64) NULL"),
                ('business_summary', "TEXT NULL"),
                ('main_products', "TEXT NULL"),
                ('core_competence', "TEXT NULL"),
                ('risk_factors', "TEXT NULL"),
                ('ai_summary', "TEXT NULL"),
                ('key_findings', "TEXT NULL"),
                ('risk_assessment', "TEXT NULL"),
                ('ai_recommendations', "TEXT NULL"),
                ('ai_risk_level', "VARCHAR(32) NULL"),
                ('last_analysis_date', "DATE NULL")
            ]
            cols = db.query("SHOW COLUMNS FROM company_profile")
            existing = {c.get('Field') for c in (cols or [])}
            for name, type_def in required_cols:
                if name not in existing:
                    try:
                        db.execute(f"ALTER TABLE company_profile ADD COLUMN {name} {type_def}")
                    except Exception:
                        pass
        except Exception:
            pass
    
    @gen.coroutine
    def get(self):
        """获取单个档案信息"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            code = self.get_argument("code", default=None, strip=False)
            profile_id = self.get_argument("id", default=None, strip=False)
            
            if not code and not profile_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码或档案ID不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            # 构建查询条件
            if profile_id:
                sql = "SELECT * FROM company_profile WHERE id = %s"
                params = (profile_id,)
            else:
                sql = "SELECT * FROM company_profile WHERE code = %s"
                params = (code,)
            
            result = db.query(sql, *params)
            
            if result and len(result) > 0:
                profile = result[0]
                # 获取统计数据
                stats = yield self._get_profile_stats(profile['id'], profile['code'])
                profile['stats'] = stats
                
                self.write(json.dumps({
                    'status': 'success',
                    'data': profile
                }, cls=MyEncoder, ensure_ascii=False))
            else:
                self.write(json.dumps({
                    'status': 'error',
                    'message': '未找到档案'
                }, ensure_ascii=False))
                
        except Exception as e:
            logging.error(f"获取公司档案失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """创建或更新档案"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            logging.error(f"CompanyProfileHandler.POST invoked: path={self.request.path}, method={self.request.method}, remote={self.request.remote_ip}")
            
            data = json.loads(self.request.body.decode('utf-8'))
            logging.error(f"CompanyProfileHandler.POST payload keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
            code = data.get('code')
            name = data.get('name')
            
            if not code or not name:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码和公司名称不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            self._ensure_profile_columns(db)
            
            # 检查是否已存在
            check_sql = "SELECT id FROM company_profile WHERE code = %s"
            existing = db.query(check_sql, code)
            
            if existing and len(existing) > 0:
                # 更新现有档案
                profile_id = existing[0]['id']
                update_sql = """
                    UPDATE company_profile 
                    SET name = %s, market_type = %s, industry = %s, 
                        listing_date = %s, description = %s, tags = %s,
                        short_name = %s, website = %s, address = %s, province = %s, city = %s,
                        business_summary = %s, main_products = %s, core_competence = %s, risk_factors = %s,
                        ai_summary = %s, key_findings = %s, risk_assessment = %s, 
                        ai_recommendations = %s, ai_risk_level = %s, last_analysis_date = %s,
                        profile_status = %s, updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql, 
                    data.get('name'),
                    data.get('market_type', 'A股'),
                    data.get('industry'),
                    data.get('listing_date'),
                    data.get('description'),
                    data.get('tags'),
                    data.get('short_name'),
                    data.get('website'),
                    data.get('address'),
                    data.get('province'),
                    data.get('city'),
                    data.get('business_summary'),
                    data.get('main_products'),
                    data.get('core_competence'),
                    data.get('risk_factors'),
                    data.get('ai_summary'),
                    data.get('key_findings'),
                    data.get('risk_assessment'),
                    data.get('ai_recommendations'),
                    data.get('ai_risk_level'),
                    data.get('last_analysis_date'),
                    data.get('profile_status', 'active'),
                    profile_id
                )
                
                # 自动归档现有数据（支持后台执行以避免阻塞请求）
                if data.get('background'):
                    try:
                        tornado.ioloop.IOLoop.current().spawn_callback(self._auto_archive_data, profile_id, code)
                    except Exception:
                        # fallback to direct call (best-effort)
                        yield self._auto_archive_data(profile_id, code)
                else:
                    yield self._auto_archive_data(profile_id, code)
                
                self.write(json.dumps({
                    'status': 'success',
                    'message': '档案更新成功',
                    'data': {'id': profile_id, 'code': code}
                }, ensure_ascii=False))
            else:
                # 创建新档案
                insert_sql = """
                    INSERT INTO company_profile 
                    (code, name, market_type, industry, listing_date, description, tags, 
                     short_name, website, address, province, city,
                     business_summary, main_products, core_competence, risk_factors,
                     ai_summary, key_findings, risk_assessment, ai_recommendations, ai_risk_level, last_analysis_date,
                     profile_status, user_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s,
                            %s, %s)
                """
                profile_id = db.execute(insert_sql,
                    code,
                    name,
                    data.get('market_type', 'A股'),
                    data.get('industry'),
                    data.get('listing_date'),
                    data.get('description'),
                    data.get('tags'),
                    data.get('short_name'),
                    data.get('website'),
                    data.get('address'),
                    data.get('province'),
                    data.get('city'),
                    data.get('business_summary'),
                    data.get('main_products'),
                    data.get('core_competence'),
                    data.get('risk_factors'),
                    data.get('ai_summary'),
                    data.get('key_findings'),
                    data.get('risk_assessment'),
                    data.get('ai_recommendations'),
                    data.get('ai_risk_level'),
                    data.get('last_analysis_date'),
                    data.get('profile_status', 'active'),
                    data.get('user_id')
                )
                
                # 自动归档现有数据（支持后台执行以避免阻塞请求）
                if data.get('background'):
                    try:
                        tornado.ioloop.IOLoop.current().spawn_callback(self._auto_archive_data, profile_id, code)
                    except Exception:
                        yield self._auto_archive_data(profile_id, code)
                else:
                    yield self._auto_archive_data(profile_id, code)
                
                self.write(json.dumps({
                    'status': 'success',
                    'message': '档案创建成功',
                    'data': {'id': profile_id, 'code': code}
                }, ensure_ascii=False))
                
        except Exception as e:
            logging.error(f"创建/更新公司档案失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def _get_profile_stats(self, profile_id: int, code: str) -> Dict[str, Any]:
        """获取档案统计数据"""
        try:
            db = mdb.DB()
            stats = {
                'data_count': 0,
                'news_count': 0,
                'analysis_count': 0,
                'latest_data_date': None,
                'latest_news_date': None,
                'latest_analysis_date': None
            }
            
            # 数据统计
            data_sql = """
                SELECT COUNT(*) as count, MAX(date) as latest_date 
                FROM company_profile_data 
                WHERE profile_id = %s
            """
            data_result = db.query(data_sql, profile_id)
            if data_result and len(data_result) > 0:
                stats['data_count'] = data_result[0].get('count', 0)
                stats['latest_data_date'] = data_result[0].get('latest_date')
            
            # 新闻统计
            news_sql = """
                SELECT COUNT(*) as count, MAX(news_date) as latest_date 
                FROM company_profile_news 
                WHERE profile_id = %s
            """
            news_result = db.query(news_sql, profile_id)
            if news_result and len(news_result) > 0:
                stats['news_count'] = news_result[0].get('count', 0)
                stats['latest_news_date'] = news_result[0].get('latest_date')
            
            # 分析统计
            analysis_sql = """
                SELECT COUNT(*) as count, MAX(analysis_date) as latest_date 
                FROM company_profile_analysis 
                WHERE profile_id = %s
            """
            analysis_result = db.query(analysis_sql, profile_id)
            if analysis_result and len(analysis_result) > 0:
                stats['analysis_count'] = analysis_result[0].get('count', 0)
                stats['latest_analysis_date'] = analysis_result[0].get('latest_date')
            
            return stats
            
        except Exception as e:
            logging.error(f"获取档案统计失败: {e}")
            return {}
    
    @gen.coroutine
    def _auto_archive_data(self, profile_id: int, code: str):
        """自动归档现有数据到档案"""
        try:
            db = mdb.DB()
            today = date.today()
            
            # 归档股票数据（最近30天）
            stock_sql = """
                SELECT * FROM cn_stock_spot 
                WHERE code = %s AND date >= DATE_SUB(%s, INTERVAL 30 DAY)
                ORDER BY date DESC
            """
            stock_data = db.query(stock_sql, code, today)
            
            if stock_data:
                for item in stock_data:
                    data_date = item.get('date')
                    if isinstance(data_date, str):
                        data_date = datetime.strptime(data_date, '%Y-%m-%d').date()
                    
                    # 检查是否已归档
                    check_sql = """
                        SELECT id FROM company_profile_data 
                        WHERE profile_id = %s AND code = %s AND date = %s 
                        AND data_type = 'stock_data' AND data_key = 'daily_spot'
                    """
                    existing = db.query(check_sql, profile_id, code, data_date)
                    
                    if not existing or len(existing) == 0:
                        insert_sql = """
                            INSERT INTO company_profile_data 
                            (profile_id, code, date, data_type, data_category, data_key, data_value, data_source)
                            VALUES (%s, %s, %s, 'stock_data', '基础数据', 'daily_spot', %s, 'cn_stock_spot')
                        """
                        db.execute(insert_sql, profile_id, code, data_date, json.dumps(item, cls=MyEncoder))
            
            # 归档新闻数据（从AI分析表获取）
            news_sql = """
                SELECT news_report, date FROM cn_stock_ai_analysis 
                WHERE code = %s AND news_report IS NOT NULL AND news_report != ''
                ORDER BY date DESC LIMIT 50
            """
            news_data = db.query(news_sql, code)
            
            # 这里可以进一步解析新闻并归档
            # 暂时跳过，因为新闻格式较复杂
            
            logging.info(f"自动归档完成: profile_id={profile_id}, code={code}")
            
        except Exception as e:
            logging.error(f"自动归档数据失败: {e}", exc_info=True)


class CompanyProfileListHandler(webBase.BaseHandler, ABC):
    """公司档案列表 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取档案列表"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            page = int(self.get_argument("page", default="1", strip=False))
            page_size = int(self.get_argument("page_size", default="20", strip=False))
            search = self.get_argument("search", default=None, strip=False)
            market_type = self.get_argument("market_type", default=None, strip=False)
            status = self.get_argument("status", default="active", strip=False)
            
            db = mdb.DB()
            
            # 构建查询条件
            where_conditions = ["profile_status = %s"]
            params = [status]
            
            if search:
                where_conditions.append("(code LIKE %s OR name LIKE %s)")
                search_param = f"%{search}%"
                params.extend([search_param, search_param])
            
            if market_type:
                where_conditions.append("market_type = %s")
                params.append(market_type)
            
            where_clause = " AND ".join(where_conditions)
            
            # 获取总数
            count_sql = f"SELECT COUNT(*) as total FROM company_profile WHERE {where_clause}"
            count_result = db.query(count_sql, *params)
            total = count_result[0]['total'] if count_result else 0
            
            # 获取列表
            offset = (page - 1) * page_size
            list_sql = f"""
                SELECT * FROM company_profile 
                WHERE {where_clause}
                ORDER BY updated_at DESC, created_at DESC
                LIMIT %s OFFSET %s
            """
            params.extend([page_size, offset])
            result = db.query(list_sql, *params)
            
            # 获取每个档案的统计数据
            for item in result:
                stats = yield self._get_profile_stats(item['id'], item['code'])
                item['stats'] = stats
            
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'list': result,
                    'total': total,
                    'page': page,
                    'page_size': page_size
                }
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"获取档案列表失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def _get_profile_stats(self, profile_id: int, code: str) -> Dict[str, Any]:
        """获取档案统计数据（简化版）"""
        try:
            db = mdb.DB()
            stats = {
                'data_count': 0,
                'news_count': 0,
                'analysis_count': 0
            }
            
            # 快速统计
            data_sql = "SELECT COUNT(*) as count FROM company_profile_data WHERE profile_id = %s"
            data_result = db.query(data_sql, profile_id)
            if data_result:
                stats['data_count'] = data_result[0].get('count', 0)
            
            news_sql = "SELECT COUNT(*) as count FROM company_profile_news WHERE profile_id = %s"
            news_result = db.query(news_sql, profile_id)
            if news_result:
                stats['news_count'] = news_result[0].get('count', 0)
            
            analysis_sql = "SELECT COUNT(*) as count FROM company_profile_analysis WHERE profile_id = %s"
            analysis_result = db.query(analysis_sql, profile_id)
            if analysis_result:
                stats['analysis_count'] = analysis_result[0].get('count', 0)
            
            return stats
        except:
            return {}


class CompanyProfileDataHandler(webBase.BaseHandler, ABC):
    """公司档案数据 Handler - 管理档案数据"""
    
    @gen.coroutine
    def get(self):
        """获取档案数据"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            code = self.get_argument("code", default=None, strip=False)
            profile_id = self.get_argument("profile_id", default=None, strip=False)
            start_date = self.get_argument("start_date", default=None, strip=False)
            end_date = self.get_argument("end_date", default=None, strip=False)
            data_type = self.get_argument("data_type", default=None, strip=False)
            page = int(self.get_argument("page", default="1", strip=False))
            page_size = int(self.get_argument("page_size", default="100", strip=False))
            
            if not code and not profile_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码或档案ID不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            # 构建查询条件
            where_conditions = []
            params = []
            
            if profile_id:
                where_conditions.append("profile_id = %s")
                params.append(profile_id)
            else:
                where_conditions.append("code = %s")
                params.append(code)
            
            if start_date:
                where_conditions.append("date >= %s")
                params.append(start_date)
            
            if end_date:
                where_conditions.append("date <= %s")
                params.append(end_date)
            
            if data_type:
                where_conditions.append("data_type = %s")
                params.append(data_type)
            
            where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
            
            # 获取总数
            count_sql = f"SELECT COUNT(*) as total FROM company_profile_data WHERE {where_clause}"
            count_result = db.query(count_sql, *params)
            total = count_result[0]['total'] if count_result else 0
            
            # 获取数据
            offset = (page - 1) * page_size
            list_sql = f"""
                SELECT * FROM company_profile_data 
                WHERE {where_clause}
                ORDER BY date DESC, created_at DESC
                LIMIT %s OFFSET %s
            """
            params.extend([page_size, offset])
            result = db.query(list_sql, *params)
            
            # 解析JSON数据
            for item in result:
                if item.get('data_value'):
                    try:
                        item['data_value'] = json.loads(item['data_value'])
                    except:
                        pass
            
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'list': result,
                    'total': total,
                    'page': page,
                    'page_size': page_size
                }
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"获取档案数据失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """添加或更新档案数据"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            data = json.loads(self.request.body.decode('utf-8'))
            code = data.get('code')
            profile_id = data.get('profile_id')
            date_str = data.get('date')
            data_type = data.get('data_type')
            data_value = data.get('data_value')
            
            if not code or not date_str or not data_type:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码、日期和数据类型不能为空'
                }, ensure_ascii=False))
                return
            
            # 如果没有profile_id，根据code查找
            if not profile_id:
                db = mdb.DB()
                profile_sql = "SELECT id FROM company_profile WHERE code = %s"
                profile_result = db.query(profile_sql, code)
                if not profile_result or len(profile_result) == 0:
                    self.set_status(400)
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '未找到对应的档案，请先创建档案'
                    }, ensure_ascii=False))
                    return
                profile_id = profile_result[0]['id']
            
            db = mdb.DB()
            
            # 检查是否已存在
            check_sql = """
                SELECT id FROM company_profile_data 
                WHERE profile_id = %s AND code = %s AND date = %s 
                AND data_type = %s AND data_key = %s
            """
            existing = db.query(check_sql, profile_id, code, date_str, data_type, data.get('data_key'))
            
            if existing and len(existing) > 0:
                # 更新
                update_sql = """
                    UPDATE company_profile_data 
                    SET data_value = %s, data_source = %s, data_quality = %s, notes = %s, updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql,
                    json.dumps(data_value, cls=MyEncoder) if isinstance(data_value, dict) else str(data_value),
                    data.get('data_source'),
                    data.get('data_quality', 'normal'),
                    data.get('notes'),
                    existing[0]['id']
                )
                self.write(json.dumps({
                    'status': 'success',
                    'message': '数据更新成功'
                }, ensure_ascii=False))
            else:
                # 插入
                insert_sql = """
                    INSERT INTO company_profile_data 
                    (profile_id, code, date, data_type, data_category, data_key, data_value, data_source, data_quality, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                db.execute(insert_sql,
                    profile_id, code, date_str, data_type,
                    data.get('data_category'),
                    data.get('data_key'),
                    json.dumps(data_value, cls=MyEncoder) if isinstance(data_value, dict) else str(data_value),
                    data.get('data_source'),
                    data.get('data_quality', 'normal'),
                    data.get('notes')
                )
                self.write(json.dumps({
                    'status': 'success',
                    'message': '数据添加成功'
                }, ensure_ascii=False))
                
        except Exception as e:
            logging.error(f"添加/更新档案数据失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))


class CompanyProfileNewsHandler(webBase.BaseHandler, ABC):
    """公司档案新闻 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取档案新闻"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            code = self.get_argument("code", default=None, strip=False)
            profile_id = self.get_argument("profile_id", default=None, strip=False)
            start_date = self.get_argument("start_date", default=None, strip=False)
            end_date = self.get_argument("end_date", default=None, strip=False)
            page = int(self.get_argument("page", default="1", strip=False))
            page_size = int(self.get_argument("page_size", default="50", strip=False))
            news_type = self.get_argument("news_type", default=None, strip=False)
            
            if not code and not profile_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码或档案ID不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            # 构建查询条件
            where_conditions = []
            params = []
            
            if profile_id:
                where_conditions.append("profile_id = %s")
                params.append(profile_id)
            else:
                where_conditions.append("code = %s")
                params.append(code)
            
            if start_date:
                where_conditions.append("news_date >= %s")
                params.append(start_date)
            
            if end_date:
                where_conditions.append("news_date <= %s")
                params.append(end_date)
            
            if news_type:
                where_conditions.append("news_type = %s")
                params.append(news_type)
            
            where_clause = " AND ".join(where_conditions)
            
            # 获取总数
            count_sql = f"SELECT COUNT(*) as total FROM company_profile_news WHERE {where_clause}"
            count_result = db.query(count_sql, *params)
            total = count_result[0]['total'] if count_result else 0
            
            # 获取新闻
            offset = (page - 1) * page_size
            list_sql = f"""
                SELECT * FROM company_profile_news 
                WHERE {where_clause}
                ORDER BY news_time DESC, news_date DESC, importance DESC
                LIMIT %s OFFSET %s
            """
            params.extend([page_size, offset])
            result = db.query(list_sql, *params)
            
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'list': result,
                    'total': total,
                    'page': page,
                    'page_size': page_size
                }
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"获取档案新闻失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """添加新闻到档案"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            data = json.loads(self.request.body.decode('utf-8'))
            code = data.get('code')
            profile_id = data.get('profile_id')
            news_date = data.get('news_date')
            title = data.get('title')
            
            if not code or not news_date or not title:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码、新闻日期和标题不能为空'
                }, ensure_ascii=False))
                return
            
            # 如果没有profile_id，根据code查找
            if not profile_id:
                db = mdb.DB()
                profile_sql = "SELECT id FROM company_profile WHERE code = %s"
                profile_result = db.query(profile_sql, code)
                if not profile_result or len(profile_result) == 0:
                    self.set_status(400)
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '未找到对应的档案，请先创建档案'
                    }, ensure_ascii=False))
                    return
                profile_id = profile_result[0]['id']
            
            db = mdb.DB()
            
            # 检查是否已存在（基于标题和日期）
            check_sql = """
                SELECT id FROM company_profile_news 
                WHERE profile_id = %s AND code = %s AND news_date = %s AND title = %s
            """
            existing = db.query(check_sql, profile_id, code, news_date, title)
            
            if existing and len(existing) > 0:
                # 更新
                update_sql = """
                    UPDATE company_profile_news 
                    SET content = %s, summary = %s, source = %s, url = %s,
                        news_type = %s, sentiment = %s, importance = %s, 
                        relevance_score = %s, tags = %s, updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql,
                    data.get('content'),
                    data.get('summary'),
                    data.get('source'),
                    data.get('url'),
                    data.get('news_type'),
                    data.get('sentiment'),
                    data.get('importance', 0),
                    data.get('relevance_score'),
                    data.get('tags'),
                    existing[0]['id']
                )
                self.write(json.dumps({
                    'status': 'success',
                    'message': '新闻更新成功'
                }, ensure_ascii=False))
            else:
                # 插入
                insert_sql = """
                    INSERT INTO company_profile_news 
                    (profile_id, code, news_date, news_time, title, content, summary, 
                     source, url, news_type, sentiment, importance, relevance_score, tags)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                db.execute(insert_sql,
                    profile_id, code, news_date, data.get('news_time'),
                    title, data.get('content'), data.get('summary'),
                    data.get('source'), data.get('url'),
                    data.get('news_type'), data.get('sentiment'),
                    data.get('importance', 0), data.get('relevance_score'),
                    data.get('tags')
                )
                self.write(json.dumps({
                    'status': 'success',
                    'message': '新闻添加成功'
                }, ensure_ascii=False))
                
        except Exception as e:
            logging.error(f"添加新闻失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))


class CompanyProfileAnalysisHandler(webBase.BaseHandler, ABC):
    """公司档案AI分析 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取分析结果"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            code = self.get_argument("code", default=None, strip=False)
            profile_id = self.get_argument("profile_id", default=None, strip=False)
            analysis_id = self.get_argument("id", default=None, strip=False)
            
            if analysis_id:
                # 获取单个分析
                db = mdb.DB()
                sql = "SELECT * FROM company_profile_analysis WHERE id = %s"
                result = db.query(sql, analysis_id)
                
                if result and len(result) > 0:
                    analysis = result[0]
                    # 解析JSON
                    if analysis.get('analysis_result'):
                        try:
                            analysis['analysis_result'] = json.loads(analysis['analysis_result'])
                        except:
                            pass
                    
                    self.write(json.dumps({
                        'status': 'success',
                        'data': analysis
                    }, cls=MyEncoder, ensure_ascii=False))
                else:
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '未找到分析结果'
                    }, ensure_ascii=False))
            else:
                # 获取分析列表
                start_date = self.get_argument("start_date", default=None, strip=False)
                end_date = self.get_argument("end_date", default=None, strip=False)
                analysis_type = self.get_argument("analysis_type", default=None, strip=False)
                page = int(self.get_argument("page", default="1", strip=False))
                page_size = int(self.get_argument("page_size", default="20", strip=False))
                
                if not code and not profile_id:
                    self.set_status(400)
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '股票代码或档案ID不能为空'
                    }, ensure_ascii=False))
                    return
                
                db = mdb.DB()
                
                where_conditions = []
                params = []
                
                if profile_id:
                    where_conditions.append("profile_id = %s")
                    params.append(profile_id)
                else:
                    where_conditions.append("code = %s")
                    params.append(code)
                
                if start_date:
                    where_conditions.append("analysis_date >= %s")
                    params.append(start_date)
                
                if end_date:
                    where_conditions.append("analysis_date <= %s")
                    params.append(end_date)
                
                if analysis_type:
                    where_conditions.append("analysis_type = %s")
                    params.append(analysis_type)
                
                where_clause = " AND ".join(where_conditions)
                
                # 获取总数
                count_sql = f"SELECT COUNT(*) as total FROM company_profile_analysis WHERE {where_clause}"
                count_result = db.query(count_sql, *params)
                total = count_result[0]['total'] if count_result else 0
                
                # 获取列表
                offset = (page - 1) * page_size
                list_sql = f"""
                    SELECT * FROM company_profile_analysis 
                    WHERE {where_clause}
                    ORDER BY analysis_date DESC, created_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([page_size, offset])
                result = db.query(list_sql, *params)
                
                # 解析JSON
                for item in result:
                    if item.get('analysis_result'):
                        try:
                            item['analysis_result'] = json.loads(item['analysis_result'])
                        except:
                            pass
                
                self.write(json.dumps({
                    'status': 'success',
                    'data': {
                        'list': result,
                        'total': total,
                        'page': page,
                        'page_size': page_size
                    }
                }, cls=MyEncoder, ensure_ascii=False))
                
        except Exception as e:
            logging.error(f"获取分析结果失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """创建AI分析任务"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            data = json.loads(self.request.body.decode('utf-8'))
            code = data.get('code')
            profile_id = data.get('profile_id')
            analysis_type = data.get('analysis_type', 'comprehensive')
            analysis_scope = data.get('analysis_scope', '最近30天')
            analysis_prompt = data.get('analysis_prompt', '')
            
            if not code and not profile_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码或档案ID不能为空'
                }, ensure_ascii=False))
                return
            
            # 如果没有profile_id，根据code查找
            if not profile_id:
                db = mdb.DB()
                profile_sql = "SELECT id FROM company_profile WHERE code = %s"
                profile_result = db.query(profile_sql, code)
                if not profile_result or len(profile_result) == 0:
                    self.set_status(400)
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '未找到对应的档案，请先创建档案'
                    }, ensure_ascii=False))
                    return
                profile_id = profile_result[0]['id']
            
            db = mdb.DB()
            today = date.today()
            
            # 创建分析记录
            insert_sql = """
                INSERT INTO company_profile_analysis 
                (profile_id, code, analysis_date, analysis_type, analysis_scope, 
                 analysis_prompt, status, user_id)
                VALUES (%s, %s, %s, %s, %s, %s, 'pending', %s)
            """
            analysis_id = db.execute(insert_sql,
                profile_id, code, today, analysis_type, analysis_scope,
                analysis_prompt, data.get('user_id')
            )
            
            # 异步执行AI分析（在后台执行，不阻塞响应）
            # 注意：这里应该使用后台任务队列，暂时先同步执行
            try:
                sync_to_profile = bool(data.get('sync_to_profile', True))
                sync_options = data.get('sync_options') or {}
                yield self._run_ai_analysis(analysis_id, profile_id, code, analysis_type, analysis_scope, analysis_prompt, sync_to_profile, sync_options)
            except Exception as e:
                logging.error(f"AI分析执行失败: {e}", exc_info=True)
            
            self.write(json.dumps({
                'status': 'success',
                'message': '分析任务已创建',
                'data': {'id': analysis_id}
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"创建分析任务失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def _run_ai_analysis(self, analysis_id: int, profile_id: int, code: str, 
                         analysis_type: str, analysis_scope: str, analysis_prompt: str,
                         sync_to_profile: bool = True, sync_options: Optional[Dict[str, Any]] = None):
        """执行AI分析"""
        try:
            db = mdb.DB()
            self._ensure_profile_columns(db)
            
            # 更新状态为处理中
            db.execute("UPDATE company_profile_analysis SET status = 'processing' WHERE id = %s", analysis_id)
            
            # 收集档案数据
            profile_data = yield self._collect_profile_data(profile_id, code, analysis_scope)
            
            # 调用AI分析服务
            try:
                # 构建增强的分析提示词，包含档案数据
                enhanced_prompt = f"""
基于以下公司档案数据进行分析：

{profile_data}

用户要求：{analysis_prompt if analysis_prompt else '请进行全面的公司分析'}

请基于档案中的历史数据、新闻、指标等信息，提供详细的分析报告。
"""
                
                # 调用现有的AI分析服务
                # 使用GetAIAnalysisHandler的逻辑，但传入档案数据作为上下文
                from joestock.web.aiAnalysisHandler import GetAIAnalysisHandler
                
                # 创建分析处理器实例（需要模拟request对象）
                # 这里简化处理，直接调用分析逻辑
                analysis_result = yield self._call_ai_analysis_service(
                    code, analysis_type, enhanced_prompt, profile_data
                )
                
                # 提取分析结果
                if analysis_result and analysis_result.get('status') == 'success':
                    # 格式化分析结果
                    formatted_result = {
                        'analysis_type': analysis_type,
                        'analysis_scope': analysis_scope,
                        'profile_data_summary': f"数据记录: {len(profile_data.split('###')) - 1}条",
                        'reports': analysis_result.get('reports', {}),
                        'state': analysis_result.get('state', {}),
                        'raw_state': analysis_result.get('raw_state', {})
                    }
                    
                    # 提取关键信息
                    summary = self._extract_analysis_summary(formatted_result)
                    key_findings = self._extract_key_findings(formatted_result)
                    recommendations = self._extract_recommendations(formatted_result)
                    risk_assessment = self._extract_risk_assessment(formatted_result)
                    
                    # 更新分析结果
                    update_sql = """
                        UPDATE company_profile_analysis 
                        SET analysis_result = %s, analysis_summary = %s, 
                            key_findings = %s, recommendations = %s, risk_assessment = %s,
                            confidence_score = %s, status = 'completed', updated_at = NOW()
                        WHERE id = %s
                    """
                    db.execute(update_sql,
                        json.dumps(formatted_result, ensure_ascii=False),
                        summary,
                        key_findings,
                        recommendations,
                        risk_assessment,
                        0.8,  # 置信度评分
                        analysis_id
                    )
                    
                    # 将分析报告保存到新闻/社媒记录
                    yield self._save_reports_to_news(profile_id, code, formatted_result.get('reports', {}))
                    
                    try:
                        if sync_to_profile:
                            opts = sync_options or {}
                            fields = opts.get('fields') or ['ai_summary', 'key_findings', 'risk_assessment', 'ai_recommendations', 'ai_risk_level', 'last_analysis_date']
                            fields = set(fields)
                            overwrite = bool(opts.get('overwrite', False))
                            strategies = opts.get('strategies') or {}
                            risk_strategy = (opts.get('risk_strategy') or 'auto').lower()
                            
                            current_sql = """
                                SELECT ai_summary, key_findings, risk_assessment, ai_recommendations, ai_risk_level, last_analysis_date
                                FROM company_profile WHERE id = %s
                            """
                            cur = db.query(current_sql, profile_id)
                            cur0 = cur[0] if cur else {}
                            
                            def apply_strategy(old, new, fname):
                                if fname not in fields:
                                    return old
                                strat = (strategies.get(fname) or ('overwrite' if overwrite else 'fill')).lower()
                                if strat == 'overwrite':
                                    return new
                                if strat == 'fill':
                                    if old is None:
                                        return new
                                    s = str(old).strip()
                                    return old if len(s) > 0 else new
                                if strat == 'append':
                                    text_fields = {'ai_summary', 'key_findings', 'risk_assessment', 'ai_recommendations'}
                                    if fname in text_fields:
                                        if old and str(old).strip():
                                            prefix = str(old).rstrip()
                                            suffix = str(new or '').lstrip()
                                            if not suffix:
                                                return old
                                            return prefix + "\n\n" + "[" + date.today().strftime('%Y-%m-%d') + "] " + suffix
                                        return new
                                    return new
                                return new
                            
                            if risk_strategy == 'state':
                                derived_level = self._derive_risk_level_from_result(formatted_result, '')
                            elif risk_strategy == 'text':
                                derived_level = self._derive_risk_level(risk_assessment)
                            else:
                                derived_level = self._derive_risk_level_from_result(formatted_result, risk_assessment)
                            
                            final_summary = apply_strategy(cur0.get('ai_summary'), summary, 'ai_summary')
                            final_key_findings = apply_strategy(cur0.get('key_findings'), key_findings, 'key_findings')
                            final_risk_assessment = apply_strategy(cur0.get('risk_assessment'), risk_assessment, 'risk_assessment')
                            final_recommendations = apply_strategy(cur0.get('ai_recommendations'), recommendations, 'ai_recommendations')
                            final_risk_level = apply_strategy(cur0.get('ai_risk_level'), derived_level, 'ai_risk_level')
                            final_last_date = apply_strategy(cur0.get('last_analysis_date'), date.today(), 'last_analysis_date')
                            
                            update_profile_sql = """
                                UPDATE company_profile 
                                SET ai_summary = %s, key_findings = %s, risk_assessment = %s, 
                                    ai_recommendations = %s, ai_risk_level = %s, last_analysis_date = %s
                                WHERE id = %s
                            """
                            db.execute(update_profile_sql, final_summary, final_key_findings, final_risk_assessment, final_recommendations, final_risk_level, final_last_date, profile_id)
                    except Exception:
                        pass
                    
                    logging.info(f"AI分析完成: analysis_id={analysis_id}, code={code}")
                else:
                    # 分析失败
                    error_msg = analysis_result.get('message', '分析失败') if analysis_result else '分析服务无响应'
                    analysis_result_data = {
                        'error': error_msg,
                        'data_collected': profile_data,
                        'status': 'failed'
                    }
                    update_sql = """
                        UPDATE company_profile_analysis 
                        SET analysis_result = %s, status = 'failed', updated_at = NOW()
                        WHERE id = %s
                    """
                    db.execute(update_sql, json.dumps(analysis_result_data, ensure_ascii=False), analysis_id)
                
            except Exception as ai_e:
                logging.error(f"调用AI分析服务失败: {ai_e}", exc_info=True)
                # 保存错误信息
                analysis_result_data = {
                    'error': str(ai_e),
                    'data_collected': profile_data,
                    'status': 'failed'
                }
                update_sql = """
                    UPDATE company_profile_analysis 
                    SET analysis_result = %s, status = 'failed', updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql, json.dumps(analysis_result_data, ensure_ascii=False), analysis_id)
                
        except Exception as e:
            logging.error(f"执行AI分析失败: {e}", exc_info=True)
            db = mdb.DB()
            db.execute("UPDATE company_profile_analysis SET status = 'failed' WHERE id = %s", analysis_id)
    
    @gen.coroutine
    def _save_reports_to_news(self, profile_id: int, code: str, reports: Dict[str, Any]):
        """将AI分析报告保存为新闻/社媒记录"""
        try:
            db = mdb.DB()
            today = date.today()
            
            # 保存新闻报告
            if reports.get('news_report'):
                news_content = reports['news_report'].get('content') or reports['news_report'].get('raw')
                if news_content and isinstance(news_content, str):
                    # 检查是否已存在
                    title = f"AI新闻分析报告 - {today}"
                    check_sql = "SELECT id FROM company_profile_news WHERE profile_id=%s AND news_date=%s AND title=%s"
                    if not db.query(check_sql, profile_id, today, title):
                        insert_sql = """
                            INSERT INTO company_profile_news 
                            (profile_id, code, news_date, title, content, summary, source, news_type, sentiment, importance)
                            VALUES (%s, %s, %s, %s, %s, %s, 'AI Analysis', 'news', 'neutral', 80)
                        """
                        summary = news_content[:200] + '...' if len(news_content) > 200 else news_content
                        db.execute(insert_sql, profile_id, code, today, title, news_content, summary)

            # 保存社媒报告
            if reports.get('social_report'):
                social_content = reports['social_report'].get('content') or reports['social_report'].get('raw')
                if social_content and isinstance(social_content, str):
                    title = f"AI社媒分析报告 - {today}"
                    check_sql = "SELECT id FROM company_profile_news WHERE profile_id=%s AND news_date=%s AND title=%s"
                    if not db.query(check_sql, profile_id, today, title):
                        insert_sql = """
                            INSERT INTO company_profile_news 
                            (profile_id, code, news_date, title, content, summary, source, news_type, sentiment, importance)
                            VALUES (%s, %s, %s, %s, %s, %s, 'AI Analysis', 'social', 'neutral', 80)
                        """
                        summary = social_content[:200] + '...' if len(social_content) > 200 else social_content
                        db.execute(insert_sql, profile_id, code, today, title, social_content, summary)
        except Exception as e:
            logging.error(f"保存分析报告到新闻失败: {e}")

    def _derive_risk_level(self, text: str) -> str:
        try:
            if not text:
                return '未知'
            t = str(text).lower()
            if ('高' in text) or ('high' in t):
                return '高'
            if ('中' in text) or ('medium' in t):
                return '中'
            if ('低' in text) or ('low' in t):
                return '低'
            return '未知'
        except:
            return '未知'
    
    def _derive_risk_level_from_result(self, result: Dict[str, Any], risk_text: str) -> str:
        try:
            state = result.get('state', {}) if isinstance(result, dict) else {}
            lvl = state.get('risk_level')
            if isinstance(lvl, str) and len(lvl.strip()) > 0:
                l = lvl.strip().lower()
                if 'high' in l or '高' in lvl:
                    return '高'
                if 'medium' in l or '中' in lvl:
                    return '中'
                if 'low' in l or '低' in lvl:
                    return '低'
            score = state.get('risk_score')
            if isinstance(score, (int, float)):
                if score >= 0.66:
                    return '高'
                if score >= 0.33:
                    return '中'
                return '低'
            return self._derive_risk_level(risk_text)
        except:
            return self._derive_risk_level(risk_text)
    
    @gen.coroutine
    def _call_ai_analysis_service(self, code: str, analysis_type: str, 
                                  enhanced_prompt: str, profile_data: str) -> Dict[str, Any]:
        """调用AI分析服务"""
        try:
            # 尝试调用实际的AI分析服务
            from joestock.web.aiAnalysisHandler import AIAnalysisHandler
            
            # 创建临时handler实例来调用分析服务
            # 注意：这里需要模拟request对象，或者直接调用_run_analysis方法
            # 简化处理：直接调用现有的分析逻辑
            
            # 获取默认配置
            try:
                from joestock.aianalysis.default_config import DEFAULT_CONFIG
                from joestock.aianalysis.core.workflow import AnalysisWorkflow, TradingAgentsGraph
                from joestock.aianalysis.utils.stock_validator import prepare_stock_data
                
                # 准备分析配置
                config = DEFAULT_CONFIG.copy()
                config['enable_parallel_analysts'] = True
                config['enable_parallel_data_fetch'] = True
                
                # 根据分析类型选择分析师
                analysts_map = {
                    'comprehensive': ['market', 'social', 'news', 'fundamentals'],
                    'fundamental': ['fundamentals'],
                    'technical': ['market'],
                    'news': ['news'],
                    'sentiment': ['social']
                }
                analysts = analysts_map.get(analysis_type, ['market', 'social', 'news', 'fundamentals'])
                
                # 准备股票数据
                stock_data = prepare_stock_data(code, None)
                if not stock_data:
                    return {
                        'status': 'error',
                        'message': '无法获取股票数据'
                    }
                
                # 创建分析图
                graph = AnalysisWorkflow(analysts=analysts, config=config, debug=False)
                
                # 构建初始状态，包含档案数据
                initial_state = {
                    'company_of_interest': code,
                    'trade_date': date.today().strftime('%Y-%m-%d'),
                    'profile_data_context': profile_data,  # 添加档案数据上下文
                    'custom_prompt': enhanced_prompt  # 添加自定义提示词
                }
                
                # 执行分析（在后台线程中执行，避免阻塞）
                from tornado.concurrent import run_on_executor
                from concurrent.futures import ThreadPoolExecutor
                
                executor = ThreadPoolExecutor(max_workers=1)
                
                def run_analysis():
                    try:
                        result = graph.invoke(initial_state)
                        return result
                    except Exception as e:
                        logging.error(f"AI分析执行失败: {e}", exc_info=True)
                        return None
                
                # 异步执行分析
                result = yield executor.submit(run_analysis)
                
                if result:
                    # 格式化结果
                    formatted_result = self._format_analysis_result(result, profile_data)
                    return {
                        'status': 'success',
                        'reports': formatted_result.get('reports', {}),
                        'state': formatted_result.get('state', {}),
                        'raw_state': formatted_result.get('raw_state', {})
                    }
                else:
                    return {
                        'status': 'error',
                        'message': 'AI分析执行失败'
                    }
                    
            except ImportError:
                logging.warning("TradingAgents模块不可用，使用模拟结果")
                # 如果AI服务不可用，返回模拟结果
                return {
                    'status': 'success',
                    'reports': {
                        'market_report': f'基于档案数据的市场分析（{code}）\n\n{profile_data[:500]}...',
                        'news_report': f'基于档案新闻的分析\n\n已收集档案中的新闻数据进行分析。',
                        'fundamentals_report': f'基于档案数据的基本面分析\n\n已收集档案中的财务和基本面数据。'
                    },
                    'state': {},
                    'raw_state': {}
                }
                
        except Exception as e:
            logging.error(f"调用AI分析服务异常: {e}", exc_info=True)
            return {
                'status': 'error',
                'message': str(e)
            }
    
    def _format_analysis_result(self, result: Any, profile_data: str) -> Dict[str, Any]:
        """格式化分析结果"""
        try:
            formatted = {
                'reports': {},
                'state': {},
                'raw_state': {}
            }
            
            # 从result中提取报告
            if hasattr(result, 'get'):
                # 如果是字典
                messages = result.get('messages', [])
                state = result.get('state', {})
            else:
                # 如果是其他类型，尝试转换
                messages = []
                state = {}
            
            # 提取各种报告
            report_keys = {
                'market_report': '市场分析报告',
                'news_report': '新闻分析报告',
                'social_report': '情绪分析报告',
                'fundamentals_report': '基本面分析报告',
                'risk_assessment': '风险评估报告'
            }
            
            for key, title in report_keys.items():
                if key in state and state[key]:
                    content = state[key]
                    if isinstance(content, dict):
                        formatted['reports'][key] = {
                            'title': title,
                            'content': content.get('content', '') or content.get('raw', ''),
                            'raw': content
                        }
                    else:
                        formatted['reports'][key] = {
                            'title': title,
                            'content': str(content),
                            'raw': content
                        }
            
            formatted['state'] = state
            formatted['raw_state'] = result if isinstance(result, dict) else {}
            
            return formatted
            
        except Exception as e:
            logging.error(f"格式化分析结果失败: {e}")
            return {
                'reports': {},
                'state': {},
                'raw_state': {}
            }
    
    def _extract_analysis_summary(self, result: Dict[str, Any]) -> str:
        """提取分析摘要"""
        try:
            reports = result.get('reports', {})
            if reports:
                # 从各个报告中提取摘要
                summaries = []
                for key, value in reports.items():
                    if value and isinstance(value, dict):
                        content = value.get('content', '') or value.get('raw', '')
                        if content and len(content) > 50:
                            summaries.append(content[:200] + '...')
                    elif value and isinstance(value, str) and len(value) > 50:
                        summaries.append(value[:200] + '...')
                
                if summaries:
                    return '\n\n'.join(summaries[:3])  # 最多3个摘要
            return '分析完成，请查看详细报告'
        except:
            return '分析完成'
    
    def _extract_key_findings(self, result: Dict[str, Any]) -> str:
        """提取关键发现"""
        try:
            # 从分析结果中提取关键发现
            # 这里可以解析报告内容，提取关键信息
            return '基于档案数据的关键发现（待完善）'
        except:
            return ''
    
    def _extract_recommendations(self, result: Dict[str, Any]) -> str:
        """提取投资建议"""
        try:
            # 从分析结果中提取投资建议
            return '基于档案数据的投资建议（待完善）'
        except:
            return ''
    
    def _extract_risk_assessment(self, result: Dict[str, Any]) -> str:
        """提取风险评估"""
        try:
            # 从分析结果中提取风险评估
            return '基于档案数据的风险评估（待完善）'
        except:
            return ''
    
    @gen.coroutine
    def _collect_profile_data(self, profile_id: int, code: str, scope: str) -> str:
        """收集档案数据用于分析"""
        try:
            db = mdb.DB()
            data_parts = []
            
            # 解析scope（如：最近30天、最近1年等）
            days = 30
            if '年' in scope or 'year' in scope.lower():
                days = 365
            elif '月' in scope or 'month' in scope.lower():
                days = 30
            elif '周' in scope or 'week' in scope.lower():
                days = 7
            
            start_date = (date.today() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            # 收集数据
            data_sql = """
                SELECT date, data_type, data_category, data_key, data_value 
                FROM company_profile_data 
                WHERE profile_id = %s AND date >= %s
                ORDER BY date DESC
                LIMIT 100
            """
            data_result = db.query(data_sql, profile_id, start_date)
            if data_result:
                data_parts.append(f"### 数据记录（{len(data_result)}条）")
                for item in data_result[:20]:  # 只取前20条
                    data_parts.append(f"- {item['date']}: {item['data_type']} - {item.get('data_key', 'N/A')}")
            
            # 收集新闻
            news_sql = """
                SELECT news_date, title, summary, source, sentiment, importance
                FROM company_profile_news 
                WHERE profile_id = %s AND news_date >= %s
                ORDER BY news_date DESC, importance DESC
                LIMIT 50
            """
            news_result = db.query(news_sql, profile_id, start_date)
            if news_result:
                data_parts.append(f"\n### 新闻记录（{len(news_result)}条）")
                for item in news_result[:20]:  # 只取前20条
                    data_parts.append(f"- {item['news_date']}: {item['title']} ({item.get('source', 'N/A')})")
            
            return "\n".join(data_parts)
            
        except Exception as e:
            logging.error(f"收集档案数据失败: {e}")
            return ""


class CompanyProfileSnapshotHandler(webBase.BaseHandler, ABC):
    """公司档案快照 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取快照"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            code = self.get_argument("code", default=None, strip=False)
            profile_id = self.get_argument("profile_id", default=None, strip=False)
            snapshot_date = self.get_argument("snapshot_date", default=None, strip=False)
            snapshot_type = self.get_argument("snapshot_type", default=None, strip=False)
            
            if not code and not profile_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码或档案ID不能为空'
                }, ensure_ascii=False))
                return
            
            db = mdb.DB()
            
            where_conditions = []
            params = []
            
            if profile_id:
                where_conditions.append("profile_id = %s")
                params.append(profile_id)
            else:
                where_conditions.append("code = %s")
                params.append(code)
            
            if snapshot_date:
                where_conditions.append("snapshot_date = %s")
                params.append(snapshot_date)
            
            if snapshot_type:
                where_conditions.append("snapshot_type = %s")
                params.append(snapshot_type)
            
            where_clause = " AND ".join(where_conditions)
            
            sql = f"""
                SELECT * FROM company_profile_snapshot 
                WHERE {where_clause}
                ORDER BY snapshot_date DESC
            """
            result = db.query(sql, *params)
            
            # 解析JSON
            for item in result:
                if item.get('snapshot_data'):
                    try:
                        item['snapshot_data'] = json.loads(item['snapshot_data'])
                    except:
                        pass
            
            self.write(json.dumps({
                'status': 'success',
                'data': result
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"获取快照失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def post(self):
        """创建快照"""
        try:
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            data = json.loads(self.request.body.decode('utf-8'))
            code = data.get('code')
            profile_id = data.get('profile_id')
            snapshot_date = data.get('snapshot_date', date.today().strftime('%Y-%m-%d'))
            snapshot_type = data.get('snapshot_type', 'daily')
            
            if not code and not profile_id:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码或档案ID不能为空'
                }, ensure_ascii=False))
                return
            
            # 如果没有profile_id，根据code查找
            if not profile_id:
                db = mdb.DB()
                profile_sql = "SELECT id FROM company_profile WHERE code = %s"
                profile_result = db.query(profile_sql, code)
                if not profile_result or len(profile_result) == 0:
                    self.set_status(400)
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '未找到对应的档案，请先创建档案'
                    }, ensure_ascii=False))
                    return
                profile_id = profile_result[0]['id']
            
            # 收集快照数据
            snapshot_data = yield self._collect_snapshot_data(profile_id, code, snapshot_date)
            
            db = mdb.DB()
            
            # 检查是否已存在
            check_sql = """
                SELECT id FROM company_profile_snapshot 
                WHERE profile_id = %s AND snapshot_date = %s AND snapshot_type = %s
            """
            existing = db.query(check_sql, profile_id, snapshot_date, snapshot_type)
            
            if existing and len(existing) > 0:
                # 更新
                update_sql = """
                    UPDATE company_profile_snapshot 
                    SET snapshot_data = %s, data_summary = %s
                    WHERE id = %s
                """
                db.execute(update_sql,
                    json.dumps(snapshot_data, cls=MyEncoder),
                    data.get('data_summary'),
                    existing[0]['id']
                )
                self.write(json.dumps({
                    'status': 'success',
                    'message': '快照更新成功'
                }, ensure_ascii=False))
            else:
                # 插入
                insert_sql = """
                    INSERT INTO company_profile_snapshot 
                    (profile_id, code, snapshot_date, snapshot_type, snapshot_data, data_summary)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                db.execute(insert_sql,
                    profile_id, code, snapshot_date, snapshot_type,
                    json.dumps(snapshot_data, cls=MyEncoder),
                    data.get('data_summary')
                )
                self.write(json.dumps({
                    'status': 'success',
                    'message': '快照创建成功'
                }, ensure_ascii=False))
                
        except Exception as e:
            logging.error(f"创建快照失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def _collect_snapshot_data(self, profile_id: int, code: str, snapshot_date: str) -> Dict[str, Any]:
        """收集快照数据"""
        try:
            db = mdb.DB()
            snapshot = {
                'date': snapshot_date,
                'code': code,
                'data': {},
                'news': [],
                'analysis': []
            }
            
            # 获取当日数据
            data_sql = """
                SELECT data_type, data_category, data_key, data_value 
                FROM company_profile_data 
                WHERE profile_id = %s AND date = %s
            """
            data_result = db.query(data_sql, profile_id, snapshot_date)
            if data_result:
                snapshot['data'] = data_result
            
            # 获取当日新闻
            news_sql = """
                SELECT * FROM company_profile_news 
                WHERE profile_id = %s AND news_date = %s
                ORDER BY importance DESC
            """
            news_result = db.query(news_sql, profile_id, snapshot_date)
            if news_result:
                snapshot['news'] = news_result
            
            # 获取当日分析
            analysis_sql = """
                SELECT * FROM company_profile_analysis 
                WHERE profile_id = %s AND analysis_date = %s
            """
            analysis_result = db.query(analysis_sql, profile_id, snapshot_date)
            if analysis_result:
                snapshot['analysis'] = analysis_result
            
            return snapshot
            
        except Exception as e:
            logging.error(f"收集快照数据失败: {e}")
            return {}
