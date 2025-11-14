#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Export selected tables from the database into Excel files.
Creates a folder named by current datetime under ./export/YYYYMMDD_HHMMSS and
writes one Excel file per category/table with filename <category>_<timestamp>.xlsx

Assumptions:
- Database connection is available via joestock.lib.database
- pandas is installed (project requires it)
"""

import os
import sys
import datetime
import logging
import warnings
import pandas as pd

# Suppress warnings from py_mini_racer and pkg_resources BEFORE any imports that might use them
warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', message='.*pkg_resources.*')
warnings.filterwarnings('ignore', module='py_mini_racer')

from joestock.lib import database as mdb
from joestock.core import tablestructure as tbs
from joestock.lib.trade_time import get_trade_date_last, get_previous_trade_date


def get_export_tables():
    """Return a dict mapping friendly name -> (table_name, table_def) to export.
    We export a compact, useful set by default."""
    # Note: TABLE_CN_STOCK_BACKTEST_DATA is not a standalone table but columns
    # that get added to other tables, so we skip it from the default export
    return {
        'stock_spot': (tbs.TABLE_CN_STOCK_SPOT['name'], tbs.TABLE_CN_STOCK_SPOT),
        'etf_spot': (tbs.TABLE_CN_ETF_SPOT['name'], tbs.TABLE_CN_ETF_SPOT),
        'stock_indicators': (tbs.TABLE_CN_STOCK_INDICATORS['name'], tbs.TABLE_CN_STOCK_INDICATORS),
        'stock_fund_flow': (tbs.TABLE_CN_STOCK_FUND_FLOW['name'], tbs.TABLE_CN_STOCK_FUND_FLOW),
        # 'stock_backtest_data' columns are merged into other tables, not a standalone table
    }


def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def rename_columns_with_cn(df, table_def):
    """Rename DataFrame columns to Chinese names based on table definition.
    
    Args:
        df: pandas DataFrame
        table_def: Table definition from tablestructure
        
    Returns:
        DataFrame with renamed columns
    """
    if table_def is None or 'columns' not in table_def:
        return df
    
    column_mapping = {}
    for col in df.columns:
        if col in table_def['columns']:
            cn_name = table_def['columns'][col].get('cn', col)
            column_mapping[col] = cn_name
        else:
            # Keep original column name if no mapping found
            column_mapping[col] = col
    
    df_renamed = df.rename(columns=column_mapping)
    return df_renamed


def check_table_exists(table_name):
    """Check if a table exists."""
    try:
        conn = mdb.get_connection()
        with conn.cursor() as cur:
            cur.execute(f"SHOW TABLES LIKE '{table_name}'")
            result = cur.fetchone()
            return result is not None
    except Exception as e:
        logging.debug(f"Error checking if table exists {table_name}: {e}")
    return False


def check_table_has_date_column(table_name):
    """Check if a table has a date column."""
    try:
        # First check if table exists
        if not check_table_exists(table_name):
            return False
        
        conn = mdb.get_connection()
        with conn.cursor() as cur:
            cur.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE 'date'")
            result = cur.fetchone()
            return result is not None
    except Exception as e:
        logging.debug(f"Error checking for date column in {table_name}: {e}")
    return False


def get_latest_date(table_name):
    """Get the latest date from a table that has a date column."""
    try:
        sql = f"SELECT MAX(`date`) as max_date FROM `{table_name}`"
        result = mdb.executeSqlFetch(sql)
        if result and result[0] and result[0][0]:
            return result[0][0]
    except Exception as e:
        logging.debug(f"No date column or error getting latest date from {table_name}: {e}")
    return None


def fetch_table_to_df(table_name, limit=None, date_only=False):
    """Fetch table into a pandas DataFrame. 
    
    Args:
        table_name: Name of the table to fetch
        limit: Optional limit on number of rows
        date_only: If True, only fetch data from the latest date
    """
    try:
        sql = f"SELECT * FROM `{table_name}`"
        
        # Add date filter if requested
        if date_only:
            # Check if table has a date column first
            if check_table_has_date_column(table_name):
                latest_date = get_latest_date(table_name)
                if latest_date:
                    sql += f" WHERE `date` = '{latest_date}'"
                    logging.info(f"Filtering {table_name} by date: {latest_date}")
                else:
                    logging.warning(f"No data with date found in {table_name}, exporting all data")
            else:
                logging.info(f"Table {table_name} has no date column, exporting all data")
        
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


def export_all(output_base=None, tables=None, date_only=True, use_chinese_names=True):
    """Export tables to Excel files.
    
    Args:
        output_base: Base directory for exports (defaults to ./export)
        tables: Dict of friendly_name -> (table_name, table_def) (defaults to get_export_tables())
        date_only: If True, only export data from the latest date (default: True)
        use_chinese_names: If True, use Chinese column names (default: True)
    """
    if output_base is None:
        output_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'export')
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    folder = os.path.join(output_base, ts)
    ensure_dir(folder)

    if tables is None:
        tables = get_export_tables()

    # Collect dataframes first
    dfs = {}
    for friendly, table_info in tables.items():
        # Unpack table info: (table_name, table_def)
        table_name = table_info[0]
        table_def = table_info[1] if isinstance(table_info, tuple) else None
        
        logging.info(f"Exporting table {table_name} -> {friendly}")
        df = fetch_table_to_df(table_name, date_only=date_only)
        if df is None or df.empty:
            logging.info(f"No data found in table {table_name}, skipping.")
            continue
        
        # Rename columns to Chinese if requested
        if use_chinese_names and table_def:
            df = rename_columns_with_cn(df, table_def)
        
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


def get_date_range_for_strategies(days_back=30):
    """Get date range for strategy export.
    
    Args:
        days_back: Number of calendar days to look back (default: 30 for one month)
        
    Returns:
        tuple: (start_date, end_date) as date objects
    """
    from joestock.core.singleton_trade_date import stock_trade_date
    
    # Suppress errors from py_mini_racer when getting trade dates
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            # Get the latest trade date
            end_date, _ = get_trade_date_last()
        except Exception as e:
            logging.debug(f"Failed to get latest trade date, using today: {e}")
            end_date = datetime.date.today()
        
        # Calculate start date by going back calendar days
        start_date = end_date - datetime.timedelta(days=days_back)
        
        # Try to find the first trade date after start_date
        try:
            trade_date = stock_trade_date().get_data()
            if trade_date:
                # Find the first trade date >= start_date
                for date in sorted(trade_date):
                    if date >= start_date:
                        start_date = date
                        break
        except Exception as e:
            logging.debug(f"Failed to get trade dates, using calendar dates: {e}")
            # If we can't get trade dates, just use calendar dates
    
    return start_date, end_date


def fetch_strategy_data(table_name, start_date, end_date):
    """Fetch strategy data within date range.
    
    Args:
        table_name: Name of the strategy table
        start_date: Start date (date object)
        end_date: End date (date object)
        
    Returns:
        pandas DataFrame with strategy data
    """
    try:
        # First check if table exists
        if not check_table_exists(table_name):
            logging.debug(f"Table {table_name} does not exist, skipping")
            return pd.DataFrame()
        
        # Check if table has date column
        if not check_table_has_date_column(table_name):
            logging.debug(f"Table {table_name} has no date column, trying to fetch all data")
            # Try to fetch all data if no date column
            try:
                sql = f"SELECT * FROM `{table_name}` LIMIT 1000"
                rows = mdb.executeSqlFetch(sql)
                if not rows:
                    return pd.DataFrame()
                
                conn = mdb.get_connection()
                with conn.cursor() as cur:
                    cur.execute(f"SELECT * FROM `{table_name}` LIMIT 1")
                    cols = [d[0] for d in cur.description]
                
                df = pd.DataFrame(rows, columns=cols)
                return df
            except Exception as e:
                logging.debug(f"Failed to fetch data from {table_name}: {e}")
                return pd.DataFrame()
        
        start_date_str = start_date.strftime("%Y-%m-%d")
        end_date_str = end_date.strftime("%Y-%m-%d")
        
        sql = f"SELECT * FROM `{table_name}` WHERE `date` >= '{start_date_str}' AND `date` <= '{end_date_str}' ORDER BY `date` DESC, `code`"
        
        rows = mdb.executeSqlFetch(sql)
        if not rows:
            return pd.DataFrame()
        
        # fetch column names
        conn = mdb.get_connection()
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM `{table_name}` LIMIT 1")
            cols = [d[0] for d in cur.description]
        
        df = pd.DataFrame(rows, columns=cols)
        return df
    except Exception as e:
        logging.debug(f"export_results.fetch_strategy_data error for {table_name}: {e}")
        return pd.DataFrame()


def export_strategies(output_base=None, days_back=30, use_chinese_names=True, include_indicators=True):
    """Export all strategy results to Excel with each strategy as a separate sheet.
    Optionally also export indicator data.
    
    Args:
        output_base: Base directory for exports (defaults to ./export)
        days_back: Number of calendar days to look back (default: 30 for one month)
        use_chinese_names: If True, use Chinese column names (default: True)
        include_indicators: If True, also export indicator data (default: True)
        
    Returns:
        tuple: (folder_path, results_dict)
    """
    if output_base is None:
        output_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'export')
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    folder = os.path.join(output_base, ts)
    ensure_dir(folder)
    
    # Get date range (recent week to recent month)
    # Use days_back to control the range (7 days = one week, 30 days = one month)
    start_date, end_date = get_date_range_for_strategies(days_back)
    
    logging.info(f"Exporting strategies from {start_date} to {end_date}")
    
    # Get all strategies
    strategies = tbs.TABLE_CN_STOCK_STRATEGIES
    
    # Collect dataframes for each strategy
    dfs = {}
    for strategy in strategies:
        table_name = strategy['name']
        strategy_cn_name = strategy['cn']
        
        logging.info(f"Exporting strategy: {strategy_cn_name} ({table_name})")
        
        df = fetch_strategy_data(table_name, start_date, end_date)
        
        if df is None or df.empty:
            logging.info(f"No data found for strategy {strategy_cn_name}, skipping.")
            continue
        
        # Rename columns to Chinese if requested
        if use_chinese_names and 'columns' in strategy:
            df = rename_columns_with_cn(df, strategy)
        
        # Use strategy Chinese name as sheet name
        dfs[strategy_cn_name] = df
    
    # Export indicator data if requested
    if include_indicators:
        logging.info("Exporting indicator data...")
        
        # Export stock indicators (latest date only for indicators to reduce file size)
        indicator_tables = {
            '股票指标数据': (tbs.TABLE_CN_STOCK_INDICATORS['name'], tbs.TABLE_CN_STOCK_INDICATORS),
            '股票指标买入': (tbs.TABLE_CN_STOCK_INDICATORS_BUY['name'], tbs.TABLE_CN_STOCK_INDICATORS_BUY),
            '股票指标卖出': (tbs.TABLE_CN_STOCK_INDICATORS_SELL['name'], tbs.TABLE_CN_STOCK_INDICATORS_SELL),
        }
        
        for indicator_name, (table_name, table_def) in indicator_tables.items():
            logging.info(f"Exporting indicator: {indicator_name} ({table_name})")
            
            # For indicators, export only latest date data to reduce file size
            # But still check if data exists within the date range
            try:
                if not check_table_exists(table_name):
                    logging.debug(f"Indicator table {table_name} does not exist, skipping")
                    continue
                
                if not check_table_has_date_column(table_name):
                    logging.debug(f"Indicator table {table_name} has no date column, skipping")
                    continue
                
                # Get latest date from the indicator table
                latest_date = get_latest_date(table_name)
                if latest_date is None:
                    logging.info(f"No data found for indicator {indicator_name}, skipping.")
                    continue
                
                # Only export if latest date is within our date range
                if latest_date < start_date or latest_date > end_date:
                    logging.info(f"Latest date {latest_date} for indicator {indicator_name} is outside range, skipping.")
                    continue
                
                # Export only latest date data
                latest_date_str = latest_date.strftime("%Y-%m-%d")
                sql = f"SELECT * FROM `{table_name}` WHERE `date` = '{latest_date_str}' ORDER BY `code`"
                
                rows = mdb.executeSqlFetch(sql)
                if not rows:
                    logging.info(f"No data found for indicator {indicator_name} on {latest_date_str}, skipping.")
                    continue
                
                # fetch column names
                conn = mdb.get_connection()
                with conn.cursor() as cur:
                    cur.execute(f"SELECT * FROM `{table_name}` LIMIT 1")
                    cols = [d[0] for d in cur.description]
                
                df = pd.DataFrame(rows, columns=cols)
                
                # Rename columns to Chinese if requested
                if use_chinese_names and table_def:
                    df = rename_columns_with_cn(df, table_def)
                
                # Use indicator Chinese name as sheet name
                dfs[indicator_name] = df
                logging.info(f"Exported indicator {indicator_name} with {len(df)} rows (date: {latest_date_str})")
            except Exception as e:
                logging.debug(f"Failed to export indicator {indicator_name}: {e}")
                continue
    
    if not dfs:
        logging.info("No data found to export.")
        return folder, {}
    
    # Single workbook containing multiple sheets (strategies + indicators)
    filename = f"strategies_export_{ts}.xlsx"
    outpath = os.path.join(folder, filename)
    
    try:
        with pd.ExcelWriter(outpath, engine='openpyxl') as writer:
            for strategy_name, df in dfs.items():
                # Excel sheet names have length limits (31 chars) and some invalid chars
                # Clean sheet name: remove invalid characters and truncate if needed
                sheet_name = strategy_name[:31]
                # Replace invalid characters for Excel sheet names
                invalid_chars = ['\\', '/', '?', '*', '[', ']', ':']
                for char in invalid_chars:
                    sheet_name = sheet_name.replace(char, '_')
                
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                logging.info(f"Wrote sheet '{sheet_name}' with {len(df)} rows")
        
        logging.info(f"Wrote consolidated workbook {outpath}")
        
        # Separate strategies and indicators in results
        strategy_sheets = [name for name in dfs.keys() if name not in ['股票指标数据', '股票指标买入', '股票指标卖出']]
        indicator_sheets = [name for name in dfs.keys() if name in ['股票指标数据', '股票指标买入', '股票指标卖出']]
        
        results = {
            'file': outpath,
            'sheets': list(dfs.keys()),
            'strategy_sheets': strategy_sheets,
            'indicator_sheets': indicator_sheets,
            'date_range': f"{start_date} to {end_date}",
            'total_strategies': len(strategy_sheets),
            'total_indicators': len(indicator_sheets)
        }
        return folder, results
    except Exception as e:
        logging.error(f"Failed writing consolidated workbook {outpath}: {e}")
        # Fallback: write individual CSVs for each strategy
        csv_results = {}
        try:
            for strategy_name, df in dfs.items():
                csv_name = f"{strategy_name}_{ts}.csv"
                # Clean filename
                invalid_chars = ['\\', '/', '?', '*', '[', ']', ':', '<', '>', '|']
                for char in invalid_chars:
                    csv_name = csv_name.replace(char, '_')
                csv_path = os.path.join(folder, csv_name)
                df.to_csv(csv_path, index=False, encoding='utf-8-sig')
                csv_results[strategy_name] = csv_path
            logging.info(f"Wrote fallback CSVs to {folder}")
            return folder, {'csvs': csv_results}
        except Exception as e2:
            logging.error(f"Fallback CSV write also failed: {e2}")
            return folder, {}


def main():
    # Suppress all warnings and errors from py_mini_racer related modules
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        
        # Suppress ERROR logs from root logger (used by stockfetch)
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.CRITICAL)
        
        try:
            # Export strategies with date range from recent week to recent month
            # days_back=30 means look back 30 calendar days (approximately one month)
            folder, results = export_strategies(days_back=30, use_chinese_names=True)
            
            print(f"Exported strategies to folder: {folder}")
            if results:
                print(f"Exported {results.get('total_strategies', 0)} strategies")
                if results.get('total_indicators', 0) > 0:
                    print(f"Exported {results.get('total_indicators', 0)} indicator tables")
                print(f"Date range: {results.get('date_range', 'N/A')}")
                print(f"Output file: {results.get('file', 'N/A')}")
                print(f"Total sheets: {len(results.get('sheets', []))}")
        finally:
            # Restore logging level
            root_logger.setLevel(logging.WARNING)


if __name__ == '__main__':
    main()
