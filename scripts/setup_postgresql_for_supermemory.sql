-- ============================================
-- PostgreSQL 数据库配置脚本（用于 Supermemory）
-- ============================================
-- 
-- 使用方法：
-- 1. 以 postgres 超级用户身份连接
-- 2. 运行此脚本：\i setup_postgresql_for_supermemory.sql
--    或：psql -U postgres -f setup_postgresql_for_supermemory.sql
-- ============================================

-- 创建数据库
CREATE DATABASE supermemory_db;

-- 连接到新数据库
\c supermemory_db

-- 创建专用用户（可选，如果使用 postgres 用户可跳过）
-- CREATE USER supermemory_user WITH PASSWORD 'your_secure_password_here';
-- GRANT ALL PRIVILEGES ON DATABASE supermemory_db TO supermemory_user;

-- 启用 pgvector 扩展（必需）
CREATE EXTENSION IF NOT EXISTS vector;

-- 验证扩展安装
SELECT * FROM pg_extension WHERE extname = 'vector';

-- 显示数据库信息
SELECT 
    datname as "数据库名",
    pg_size_pretty(pg_database_size(datname)) as "大小"
FROM pg_database 
WHERE datname = 'supermemory_db';

-- 显示已安装的扩展
\dx

-- 测试向量功能
DO $$
BEGIN
    -- 创建测试表
    CREATE TABLE IF NOT EXISTS test_vectors (
        id serial PRIMARY KEY,
        embedding vector(3)
    );
    
    -- 插入测试数据
    INSERT INTO test_vectors (embedding) VALUES ('[1,2,3]');
    
    -- 查询测试
    PERFORM * FROM test_vectors;
    
    -- 清理测试表
    DROP TABLE test_vectors;
    
    RAISE NOTICE '✅ pgvector 扩展测试成功！';
END $$;

-- 显示连接信息
SELECT 
    current_database() as "当前数据库",
    current_user as "当前用户",
    version() as "PostgreSQL 版本";

\echo ''
\echo '========================================'
\echo '✅ 数据库配置完成！'
\echo '========================================'
\echo ''
\echo '连接字符串格式：'
\echo 'postgresql://用户名:密码@localhost:5432/supermemory_db'
\echo ''
\echo '示例（使用 postgres 用户）：'
\echo 'postgresql://postgres:your_password@localhost:5432/supermemory_db'
\echo ''
\echo '示例（使用专用用户）：'
\echo 'postgresql://supermemory_user:your_password@localhost:5432/supermemory_db'
\echo ''
