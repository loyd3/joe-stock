#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Migrate current in-code generated menus into `system_menu` table.

Usage:
  python scripts/migrate_menus.py            # do a dry-run and print SQL
  python scripts/migrate_menus.py --exec     # execute inserts against DB

This script will read menu definitions from `joestock.core.singleton_stock_web_module_data`
and also add the AI analysis menu. It can either print SQL statements (dry-run)
or insert the rows directly using `joestock.lib.database.executeSql`.
"""
import argparse
import json
import sys

from joestock.core.singleton_stock_web_module_data import stock_web_module_data
from joestock.web import base as web_base

try:
    from joestock.lib import database as db
except Exception:
    db = None


def build_menu_rows():
    rows = []
    # get data_list from existing singleton
    data_list = stock_web_module_data().get_data_list()
    # data_list contains web_module_data objects; we map fields
    for idx, m in enumerate(data_list):
        row = {
            'type': getattr(m, 'type', None),
            'name': getattr(m, 'name', None),
            'url': getattr(m, 'url', None) or (f"/joestock/data?table_name={getattr(m,'table_name',None)}" if getattr(m,'table_name', None) else None),
            'icon': getattr(m, 'ico', None),
            'table_name': getattr(m, 'table_name', None),
            'spa_path': getattr(m, 'url', None) if getattr(m, 'url', None) and str(getattr(m,'url')).startswith('/') else (getattr(m,'table_name', None) and f"/data/{getattr(m,'table_name')}"),
            'order': idx,
            'is_enabled': 1,
            'is_realtime': 1 if getattr(m, 'is_realtime', False) else 0,
            'order_columns': getattr(m, 'order_columns', None),
            'order_by': getattr(m, 'order_by', None)
        }
        rows.append(row)

    return rows


def print_sql(rows):
    print('-- INSERT statements for system_menu')
    for r in rows:
        cols = []
        vals = []
        for k in ('type','name','url','icon','table_name','spa_path','order','is_enabled','is_realtime','order_columns','order_by'):
            cols.append(f'`{k}`')
            v = r.get(k)
            if v is None:
                vals.append('NULL')
            else:
                s = str(v).replace("'", "''")
                vals.append(f"'{s}'")
        print(f"INSERT IGNORE INTO `system_menu` ({','.join(cols)}) VALUES ({','.join(vals)});")


def exec_insert(rows):
    if db is None:
        print('Database helper not available (joestock.lib.database). Cannot execute inserts.')
        return
    # ensure table exists
    if not db.checkTableIsExist('system_menu'):
        print('system_menu table does not exist. Please run migrations/0001_create_system_menu.sql first.')
        return
    for r in rows:
        sql = '''INSERT IGNORE INTO system_menu
        (type, name, url, icon, table_name, spa_path, `order`, is_enabled, is_realtime, order_columns, order_by)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)'''
        params = (
            r.get('type'), r.get('name'), r.get('url'), r.get('icon'), r.get('table_name'), r.get('spa_path'),
            r.get('order', 0), int(bool(r.get('is_enabled', 1))), int(bool(r.get('is_realtime', 0))), r.get('order_columns'), r.get('order_by')
        )
        ok = db.executeSql(sql, params)
        print('Inserted', r.get('name'), '->', 'OK' if ok else 'FAILED')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--exec', action='store_true', help='Execute inserts against DB')
    args = parser.parse_args()
    rows = build_menu_rows()
    if args.exec:
        exec_insert(rows)
    else:
        print_sql(rows)


if __name__ == '__main__':
    main()
