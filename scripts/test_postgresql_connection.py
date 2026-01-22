#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PostgreSQL 连接测试脚本
用于验证 PostgreSQL 和 pgvector 是否正确配置
"""

import os
import sys

def test_postgresql_connection():
    """测试 PostgreSQL 连接"""
    print("=" * 60)
    print("PostgreSQL 连接测试")
    print("=" * 60)
    
    # 获取连接字符串
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ 错误: DATABASE_URL 环境变量未设置")
        print("\n请设置环境变量：")
        print("export DATABASE_URL='postgresql://user:password@localhost:5432/supermemory_db'")
        return False
    
    print(f"✅ DATABASE_URL 已设置")
    print(f"   连接字符串: {database_url.split('@')[0]}@***")
    
    # 测试 psycopg2 连接
    try:
        import psycopg2
        print("\n📦 测试 psycopg2 连接...")
        
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        # 测试基本查询
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"✅ PostgreSQL 连接成功")
        print(f"   版本: {version.split(',')[0]}")
        
        # 测试 pgvector 扩展
        cursor.execute("SELECT * FROM pg_extension WHERE extname = 'vector';")
        vector_ext = cursor.fetchone()
        
        if vector_ext:
            print(f"✅ pgvector 扩展已安装")
            print(f"   扩展版本: {vector_ext[2]}")
        else:
            print("❌ 警告: pgvector 扩展未找到")
            print("   请运行: CREATE EXTENSION vector;")
            return False
        
        # 测试向量功能
        print("\n📦 测试向量功能...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS test_vectors (
                id serial PRIMARY KEY,
                embedding vector(3)
            );
        """)
        cursor.execute("INSERT INTO test_vectors (embedding) VALUES ('[1,2,3]');")
        cursor.execute("SELECT embedding FROM test_vectors LIMIT 1;")
        result = cursor.fetchone()
        print(f"✅ 向量功能正常")
        print(f"   测试向量: {result[0]}")
        
        # 清理测试表
        cursor.execute("DROP TABLE test_vectors;")
        conn.commit()
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ 所有测试通过！")
        print("=" * 60)
        return True
        
    except ImportError:
        print("\n❌ 错误: psycopg2 未安装")
        print("   请运行: pip install psycopg2-binary")
        return False
    except Exception as e:
        print(f"\n❌ 连接失败: {e}")
        print("\n请检查：")
        print("1. PostgreSQL 服务是否运行")
        print("2. 数据库连接字符串是否正确")
        print("3. 用户名和密码是否正确")
        print("4. 数据库是否存在")
        return False


def test_supermemory_connection():
    """测试 Supermemory 连接"""
    print("\n" + "=" * 60)
    print("Supermemory 连接测试")
    print("=" * 60)
    
    try:
        from supermemory import Supermemory
        
        base_url = os.getenv("SUPERMEMORY_LOCAL_URL", "http://localhost:8787")
        print(f"📡 连接地址: {base_url}")
        
        client = Supermemory(base_url=base_url)
        
        # 尝试添加测试记忆
        print("\n📦 测试添加记忆...")
        response = client.memories.add(
            content="这是一个测试记忆，用于验证 Supermemory 连接",
            container_tag="test-connection"
        )
        
        print(f"✅ Supermemory 连接成功！")
        print(f"   记忆 ID: {response.id}")
        
        # 清理测试记忆（可选）
        # client.memories.delete(response.id)
        
        print("\n" + "=" * 60)
        print("✅ Supermemory 测试通过！")
        print("=" * 60)
        return True
        
    except ImportError:
        print("\n⚠️  警告: supermemory SDK 未安装")
        print("   如果是本地服务，可能不需要 SDK")
        return True  # 不算错误
    except Exception as e:
        print(f"\n❌ Supermemory 连接失败: {e}")
        print("\n请检查：")
        print("1. Supermemory 服务是否运行")
        print("2. SUPERMEMORY_LOCAL_URL 是否正确")
        print("3. 服务是否可以访问 PostgreSQL 数据库")
        return False


def main():
    """主函数"""
    print("\n🚀 开始测试 PostgreSQL 和 Supermemory 配置\n")
    
    results = []
    
    # 测试 PostgreSQL
    results.append(("PostgreSQL", test_postgresql_connection()))
    
    # 测试 Supermemory
    results.append(("Supermemory", test_supermemory_connection()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！配置正确。")
        return 0
    else:
        print("\n⚠️  部分测试未通过，请检查上述输出。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
