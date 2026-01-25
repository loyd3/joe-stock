#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import json
import joestock.web.base as webBase

__author__ = 'joe '
__date__ = '2023/3/10 '


# 关注股票。
class SaveCollectHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        import datetime
        import joestock.core.tablestructure as tbs
        from joestock.web.user_utils import get_user_id_from_session
        
        code = self.get_argument("code", default=None, strip=False)
        otype = self.get_argument("otype", default=None, strip=False)
        
        if not code:
            self.write({"status": "error", "message": "股票代码不能为空"})
            return
        
        try:
            user_id = get_user_id_from_session(self)
            table_name = tbs.TABLE_CN_STOCK_ATTENTION['name']
            
            if otype == '1':
                # 删除收藏
                if user_id:
                    # 已登录用户：删除指定用户的收藏
                    sql = f"DELETE FROM `{table_name}` WHERE `code` = %s AND `user_id` = %s"
                    self.db.execute(sql, code, user_id)
                else:
                    # 未登录用户：删除没有 user_id 的记录（向后兼容）
                    sql = f"DELETE FROM `{table_name}` WHERE `code` = %s AND `user_id` IS NULL"
                    self.db.execute(sql, code)
            else:
                # 添加收藏
                if user_id:
                    # 已登录用户：检查是否已存在该用户的收藏
                    check_sql = f"SELECT code FROM `{table_name}` WHERE `code` = %s AND `user_id` = %s"
                    existing = self.db.query(check_sql, code, user_id)
                    # 确保 existing 是一个列表，避免 None 导致的判断错误
                    if existing is None:
                        existing = []
                    if not existing:
                        sql = f"INSERT INTO `{table_name}`(`datetime`, `code`, `user_id`) VALUES(%s, %s, %s)"
                        self.db.execute(sql, datetime.datetime.now(), code, user_id)
                else:
                    # 未登录用户：检查是否已存在（没有 user_id 的记录）
                    check_sql = f"SELECT code FROM `{table_name}` WHERE `code` = %s AND `user_id` IS NULL"
                    existing = self.db.query(check_sql, code)
                    # 确保 existing 是一个列表，避免 None 导致的判断错误
                    if existing is None:
                        existing = []
                    if not existing:
                        sql = f"INSERT INTO `{table_name}`(`datetime`, `code`) VALUES(%s, %s)"
                        self.db.execute(sql, datetime.datetime.now(), code)
            
            self.write({"status": "success", "data": {}})
        except Exception as e:
            err = {"status": "error", "message": str(e)}
            logging.error(f"收藏操作失败: {e}", exc_info=True)
            self.write(err)


# 获取收藏列表
class GetFavoritesHandler(webBase.BaseHandler, ABC):
    def get(self):
        import joestock.core.tablestructure as tbs
        import json
        from joestock.web.user_utils import get_user_id_from_session
        
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            user_id = get_user_id_from_session(self)
            table_name = tbs.TABLE_CN_STOCK_ATTENTION['name']
            
            # 获取收藏列表，关联股票基础信息
            # 使用子查询获取每个股票的最新数据
            if user_id:
                # 已登录用户：只获取该用户的收藏
                sql = f"""SELECT a.code, a.datetime as collect_time,
                         s.name, s.date, s.new_price, s.change_rate, s.volume, s.deal_amount
                         FROM `{table_name}` a
                         LEFT JOIN (
                             SELECT code, name, date, new_price, change_rate, volume, deal_amount
                             FROM `cn_stock_spot` s1
                             WHERE s1.date = (
                                 SELECT MAX(date) FROM `cn_stock_spot` WHERE code = s1.code
                             )
                         ) s ON a.code = s.code
                         WHERE a.user_id = %s
                         ORDER BY a.datetime DESC"""
                favorites = self.db.query(sql, user_id)
            else:
                # 未登录用户：只获取没有 user_id 的记录（向后兼容）
                sql = f"""SELECT a.code, a.datetime as collect_time,
                         s.name, s.date, s.new_price, s.change_rate, s.volume, s.deal_amount
                         FROM `{table_name}` a
                         LEFT JOIN (
                             SELECT code, name, date, new_price, change_rate, volume, deal_amount
                             FROM `cn_stock_spot` s1
                             WHERE s1.date = (
                                 SELECT MAX(date) FROM `cn_stock_spot` WHERE code = s1.code
                             )
                         ) s ON a.code = s.code
                         WHERE a.user_id IS NULL
                         ORDER BY a.datetime DESC"""
                favorites = self.db.query(sql)
            
            # 确保 favorites 是一个列表，避免 None 导致的迭代错误
            if favorites is None:
                favorites = []
            
            # 获取每个股票的AI分析信息（最新的）
            result = []
            for fav in favorites:
                code = fav.get('code')
                if not code:
                    continue
                
                # 获取最新的AI分析结果
                analysis_sql = """SELECT decision_action, decision_confidence, decision_reasoning, 
                                 date, created_at
                                 FROM cn_stock_ai_analysis 
                                 WHERE code = %s 
                                 ORDER BY created_at DESC LIMIT 1"""
                analysis = self.db.query(analysis_sql, code)
                
                # 确保 analysis 是一个列表，避免 None 导致的迭代错误
                if analysis is None:
                    analysis = []
                
                stock_info = {
                    'code': code,
                    'name': fav.get('name', ''),
                    'collect_time': fav.get('collect_time', ''),
                    'latest_date': fav.get('date', ''),
                    'new_price': float(fav.get('new_price', 0)) if fav.get('new_price') else 0,
                    'change_rate': float(fav.get('change_rate', 0)) if fav.get('change_rate') else 0,
                    'volume': int(fav.get('volume', 0)) if fav.get('volume') else 0,
                    'deal_amount': int(fav.get('deal_amount', 0)) if fav.get('deal_amount') else 0,
                    'has_analysis': False,
                    'analysis': None
                }
                
                if analysis and len(analysis) > 0:
                    analysis_data = analysis[0]
                    stock_info['has_analysis'] = True
                    stock_info['analysis'] = {
                        'action': analysis_data.get('decision_action', ''),
                        'confidence': float(analysis_data.get('decision_confidence', 0)) if analysis_data.get('decision_confidence') else 0,
                        'reasoning': analysis_data.get('decision_reasoning', ''),
                        'date': analysis_data.get('date', ''),
                        'created_at': analysis_data.get('created_at', '')
                    }
                
                result.append(stock_info)
            
            response = {
                "status": "success",
                "data": result,
                "total": len(result)
            }
            self.write(json.dumps(response, ensure_ascii=False, default=str))
        except Exception as e:
            logging.error(f"获取收藏列表失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"获取收藏列表失败: {str(e)}",
                "data": []
            }
            self.write(json.dumps(error_response, ensure_ascii=False))
