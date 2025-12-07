#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Run SQL migration file to update database schema and data.
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from joestock.lib import database as db

def run_sql_file(file_path):
    """Execute SQL statements from a file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Split SQL statements by semicolon, but handle cases where semicolon is in string
        statements = []
        current_statement = []
        in_string = False
        string_char = None
        
        for char in sql_content:
            if char in ("'", '"') and not in_string:
                in_string = True
                string_char = char
                current_statement.append(char)
            elif char == string_char and in_string:
                in_string = False
                current_statement.append(char)
            elif char == ';' and not in_string:
                current_statement.append(char)
                statements.append(''.join(current_statement))
                current_statement = []
            else:
                current_statement.append(char)
        
        # Execute each statement
        for i, stmt in enumerate(statements):
            stmt = stmt.strip()
            if stmt and not stmt.startswith('--') and not stmt.startswith('#'):
                try:
                    db.executeSql(stmt)
                    print(f"✓ Executed statement {i+1}")
                except Exception as e:
                    print(f"✗ Error executing statement {i+1}: {e}")
                    print(f"  SQL: {stmt}")
                    # Continue execution for other statements
        
        print(f"\nMigration completed. Executed {len(statements)} statements.")
        return True
        
    except Exception as e:
        print(f"Error running migration: {e}")
        return False

if __name__ == "__main__":
    migration_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'migrations', '0002_add_parent_id_to_system_menu.sql')
    
    if not os.path.exists(migration_file):
        print(f"Migration file not found: {migration_file}")
        sys.exit(1)
    
    print(f"Running migration from: {migration_file}")
    run_sql_file(migration_file)
