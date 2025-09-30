#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Export selected tables from the database into Excel files.
Creates a folder named by current datetime under ./export/YYYYMMDD_HHMMSS and
writes one Excel file per category/table with filename <category>_<timestamp>.xlsx

Assumptions:
- Database connection is available via instock.lib.database
- pandas is installed (project requires it)
"""

import os
import datetime
import logging
import pandas as pd

from instock.lib import database as mdb
from instock.core import tablestructure as tbs


def get_export_tables():
    """Return a dict mapping friendly name -> table_name to export.
    We export a compact, useful set by default."""
    return {
        'stock_spot': tbs.TABLE_CN_STOCK_SPOT['name'],
        'etf_spot': tbs.TABLE_CN_ETF_SPOT['name'],
        'stock_indicators': tbs.TABLE_CN_STOCK_INDICATORS['name'],
        'stock_fund_flow': tbs.TABLE_CN_STOCK_FUND_FLOW['name'],
        'stock_backtest': tbs.TABLE_CN_STOCK_BACKTEST_DATA['name'],
    }


def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def fetch_table_to_df(table_name, limit=None):
    """Fetch whole table into a pandas DataFrame. Optionally limit rows."""
    try:
        sql = f"SELECT * FROM `{table_name}`"
        if limit:
            sql += f" LIMIT {int(limit)}"
        rows = mdb.executeSqlFetch(sql)
        if not rows:
            return pd.DataFrame()
        # fetch column names via a lightweight query
        conn = mdb.get_connection()
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM `{table_name}` LIMIT 1")
            cols = [d[0] for d in cur.description]
        df = pd.DataFrame(rows, columns=cols)
        return df
    except Exception as e:
        logging.error(f"export_results.fetch_table_to_df error for {table_name}: {e}")
        return pd.DataFrame()


def export_all(output_base=None, tables=None):
    if output_base is None:
        output_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'export')
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    folder = os.path.join(output_base, ts)
    ensure_dir(folder)

    if tables is None:
        tables = get_export_tables()

    # Collect dataframes first
    dfs = {}
    for friendly, table in tables.items():
        logging.info(f"Exporting table {table} -> {friendly}")
        df = fetch_table_to_df(table)
        if df is None or df.empty:
            logging.info(f"No data found in table {table}, skipping.")
            continue
        dfs[friendly] = df

    if not dfs:
        logging.info("No tables had data to export.")
        return folder, {}

    # Single workbook containing multiple sheets
    filename = f"export_{ts}.xlsx"
    outpath = os.path.join(folder, filename)
    try:
        with pd.ExcelWriter(outpath, engine='openpyxl') as writer:
            for friendly, df in dfs.items():
                # Excel sheet names have length limits and some invalid chars; keep simple friendly names
                sheet_name = friendly[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        logging.info(f"Wrote consolidated workbook {outpath}")
        results = {'file': outpath, 'sheets': list(dfs.keys())}
        return folder, results
    except Exception as e:
        logging.error(f"Failed writing consolidated workbook {outpath}: {e}")
        # Fallback: write individual CSVs for each dataframe
        csv_results = {}
        try:
            for friendly, df in dfs.items():
                csv_name = f"{friendly}_{ts}.csv"
                csv_path = os.path.join(folder, csv_name)
                df.to_csv(csv_path, index=False)
                csv_results[friendly] = csv_path
            logging.info(f"Wrote fallback CSVs to {folder}")
            return folder, {'csvs': csv_results}
        except Exception as e2:
            logging.error(f"Fallback CSV write also failed: {e2}")
            return folder, {}


def main():
    logging.basicConfig(level=logging.INFO)
    folder, results = export_all()
    print(f"Exported to folder: {folder}")


if __name__ == '__main__':
    main()
