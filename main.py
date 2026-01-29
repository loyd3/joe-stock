#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
joestock 股票系统主入口程序
提供统一的系统启动入口，支持Web服务、数据库初始化等功能
"""

import os
import sys

# 在导入项目模块之前，先导入 joestock 包以触发兼容性修复
# 这样可以确保在调试器尝试修补线程模块之前就完成修复
# 注意：这必须在 sys.path 设置之前执行
try:
    # 先设置项目路径
    from pathlib import Path
    project_root = Path(__file__).parent.absolute()
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    # 然后导入 joestock 包以触发兼容性修复
    import joestock  # 这会触发 joestock/__init__.py 中的兼容性修复
except (ImportError, Exception):
    pass  # 如果导入失败，继续执行

import argparse
import logging
import socket
import subprocess
import shutil
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

# 设置日志
log_dir = project_root / "joestock" / "log"
log_dir.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / "main.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def _latest_mtime(target: Path) -> float:
    latest = 0.0
    if not target.exists():
        return latest
    if target.is_file():
        return target.stat().st_mtime
    for root, _, files in os.walk(target):
        for filename in files:
            fpath = Path(root) / filename
            try:
                latest = max(latest, fpath.stat().st_mtime)
            except FileNotFoundError:
                continue
    return latest


def ensure_frontend_assets(force_build: bool = False, skip_check: bool = False) -> bool:
    """确保前端构建产物存在"""
    if skip_check:
        logger.info("跳过前端构建检查 (--skip-frontend-check)")
        return True

    frontend_dir = project_root / "joestock" / "web" / "frontend"
    dist_entry = project_root / "joestock" / "web" / "static" / "dist" / "assets" / "index.js"

    if not frontend_dir.exists():
        logger.debug("未检测到前端源码目录，跳过前端检查")
        return True

    # 查找 npm 命令，优先使用 nvm 安装的版本
    npm_cmd = None
    if sys.platform != 'win32':
        # 优先查找 nvm 安装的 Node.js
        nvm_dir = os.environ.get('NVM_DIR', os.path.expanduser('~/.nvm'))
        nvm_versions_path = os.path.join(nvm_dir, 'versions', 'node')
        if os.path.exists(nvm_versions_path):
            try:
                versions = [d for d in os.listdir(nvm_versions_path) 
                          if os.path.isdir(os.path.join(nvm_versions_path, d))]
                if versions:
                    # 按版本号排序，取最新的
                    versions.sort(reverse=True)
                    latest_version = versions[0]
                    nvm_npm = os.path.join(nvm_versions_path, latest_version, 'bin', 'npm')
                    if os.path.exists(nvm_npm):
                        npm_cmd = nvm_npm
                        logger.debug(f"使用 nvm Node.js 版本: {latest_version}")
            except (OSError, ValueError):
                pass
    
    # 如果没找到 nvm 的 npm，使用系统 PATH 中的 npm
    if not npm_cmd:
        npm_cmd = shutil.which("npm.cmd" if sys.platform == 'win32' else "npm") or shutil.which("npm")
    
    if not npm_cmd:
        logger.error("未检测到 npm，请先安装 Node.js 并确保 npm 在系统 PATH 中")
        logger.error("可从 https://nodejs.org/ 下载 LTS 版本")
        logger.error("安装完毕后需要重新打开终端")
        return False

    need_build = force_build or not dist_entry.exists()

    if not need_build:
        src_mtime = _latest_mtime(frontend_dir / "src")
        pkg_json = frontend_dir / "package.json"
        src_mtime = max(src_mtime, _latest_mtime(pkg_json))
        dist_mtime = _latest_mtime(dist_entry)
        if src_mtime > dist_mtime:
            need_build = True

    if not need_build:
        logger.info("前端资源已是最新，无需构建")
        return True

    logger.info("开始构建前端资源 (npm run build)...")

    # 准备环境变量，确保继承当前 shell 的环境
    env = os.environ.copy()
    # 在 macOS/Linux 上，确保 PATH 包含常见的 Node.js 安装路径
    if sys.platform != 'win32':
        # 如果 npm_cmd 是完整路径，确保其所在目录在 PATH 中
        if os.path.isabs(npm_cmd):
            npm_dir = os.path.dirname(npm_cmd)
            env['PATH'] = f"{npm_dir}:{env.get('PATH', '')}"
        
        # 查找所有可能的 nvm node 版本路径
        nvm_dir = os.environ.get('NVM_DIR', os.path.expanduser('~/.nvm'))
        nvm_versions_path = os.path.join(nvm_dir, 'versions', 'node')
        
        # 添加常见的 Node.js 安装路径到 PATH
        common_node_paths = [
            '/usr/local/bin',
            '/opt/homebrew/bin',
            os.path.expanduser('~/.local/bin'),
        ]
        
        if os.path.exists(nvm_versions_path):
            # 添加所有 nvm node 版本的 bin 目录（优先使用最新版本）
            try:
                versions = [d for d in os.listdir(nvm_versions_path) 
                          if os.path.isdir(os.path.join(nvm_versions_path, d))]
                if versions:
                    # 按版本号排序，最新的放在最前面
                    versions.sort(reverse=True)
                    for version in versions:
                        version_bin = os.path.join(nvm_versions_path, version, 'bin')
                        if os.path.isdir(version_bin):
                            common_node_paths.insert(0, version_bin)
            except OSError:
                pass
        
        current_path = env.get('PATH', '')
        for path in common_node_paths:
            if path not in current_path and os.path.exists(path):
                current_path = f"{path}:{current_path}"
        env['PATH'] = current_path

    node_modules = frontend_dir / "node_modules"
    if not node_modules.exists():
        logger.info("未检测到 node_modules，正在执行 npm install ...")
        result = subprocess.run(
            [npm_cmd, "install"],
            cwd=str(frontend_dir),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="ignore",
            env=env
        )
        if result.returncode != 0:
            logger.error("npm install 失败，请确认已安装 Node.js / npm")
            logger.error(result.stderr.strip())
            return False
    else:
        logger.info("检测到 node_modules，跳过依赖安装")

    result = subprocess.run(
        [npm_cmd, "run", "build"],
        cwd=str(frontend_dir),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="ignore",
        env=env
    )
    if result.returncode != 0:
        logger.error("npm run build 失败，输出如下：")
        # 同时输出 stdout 和 stderr，因为错误信息可能在任一输出中
        if result.stdout.strip():
            logger.error("标准输出：")
            logger.error(result.stdout.strip())
        if result.stderr.strip():
            logger.error("错误输出：")
            logger.error(result.stderr.strip())
        return False

    if dist_entry.exists():
        logger.info("✅ 前端构建完成")
        return True

    logger.error("构建完成但未找到 dist 产物，请检查前端项目配置")
    return False


def check_dependencies():
    """检查必要的依赖"""
    missing = []
    try:
        import tornado
    except ImportError:
        missing.append("tornado")
    
    try:
        import pandas
    except ImportError:
        missing.append("pandas")
    
    try:
        import pymysql
    except ImportError:
        missing.append("pymysql")
    
    if missing:
        logger.error(f"缺少必要的依赖包: {', '.join(missing)}")
        logger.error("请运行: pip install -r requirements.txt")
        return False
    
    return True


def check_database():
    """检查数据库连接"""
    try:
        import joestock.lib.database as mdb
        # 尝试连接数据库
        from joestock.lib.torndb import Connection
        conn = Connection(**mdb.MYSQL_CONN_TORNDB)
        conn.query("SELECT 1")
        conn.close()
        logger.info("数据库连接检查成功")
        logger.info(f"数据库: {mdb.MYSQL_CONN_TORNDB['database']}@{mdb.MYSQL_CONN_TORNDB['host']}")
        return True
    except Exception as e:
        logger.warning(f"数据库连接检查失败: {e}")
        logger.warning("请确保MySQL服务已启动，并且数据库配置正确")
        logger.warning("默认配置: root@127.0.0.1:3306/stock")
        return False


def init_database():
    """初始化数据库"""
    try:
        logger.info("开始初始化数据库...")
        from joestock.job import init_job
        init_job.main()
        logger.info("数据库初始化完成")
        return True
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        return False


def check_port_available(port, host='localhost'):
    """检查端口是否可用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex((host, port))
            return result != 0  # 0表示端口被占用
    except Exception:
        return True


def get_port_process(port):
    """获取占用端口的进程ID"""
    try:
        if sys.platform == 'win32':
            # Windows系统
            import subprocess
            result = subprocess.run(
                ['netstat', '-ano'],
                capture_output=True,
                text=True,
                encoding='gbk' if sys.platform == 'win32' else 'utf-8'
            )
            lines = result.stdout.split('\n')
            for line in lines:
                if f':{port}' in line and 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) > 0:
                        # 找到PID（最后一列）
                        for part in reversed(parts):
                            if part.isdigit():
                                return int(part)
        else:
            # Linux/Mac系统
            import subprocess
            result = subprocess.run(
                ['lsof', '-ti', f':{port}'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0 and result.stdout.strip():
                return int(result.stdout.strip().split('\n')[0])
    except Exception as e:
        logger.debug(f"获取端口进程失败: {e}")
    return None


def kill_process(pid):
    """结束指定进程"""
    try:
        if sys.platform == 'win32':
            # Windows系统
            import subprocess
            result = subprocess.run(
                ['taskkill', '/PID', str(pid), '/F'],
                capture_output=True,
                text=True,
                encoding='gbk'
            )
            if result.returncode == 0:
                logger.info(f"已成功结束进程 {pid}")
                return True
            else:
                logger.warning(f"结束进程 {pid} 失败: {result.stderr}")
                return False
        else:
            # Linux/Mac系统
            import subprocess
            result = subprocess.run(
                ['kill', '-9', str(pid)],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                logger.info(f"已成功结束进程 {pid}")
                return True
            else:
                logger.warning(f"结束进程 {pid} 失败")
                return False
    except Exception as e:
        logger.error(f"结束进程 {pid} 时出错: {e}")
        return False


def get_process_name(pid):
    """获取进程名称"""
    try:
        if sys.platform == 'win32':
            import subprocess
            result = subprocess.run(
                ['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'],
                capture_output=True,
                text=True,
                encoding='gbk'
            )
            if result.returncode == 0 and result.stdout.strip():
                # CSV格式: "进程名","PID","会话名","会话#","内存使用"
                parts = result.stdout.strip().split(',')
                if len(parts) > 0:
                    return parts[0].strip('"')
        else:
            import subprocess
            result = subprocess.run(
                ['ps', '-p', str(pid), '-o', 'comm='],
                capture_output=True,
                text=True
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
    except Exception:
        pass
    return None


def start_web_service(port=9988, host='localhost', auto_kill=False):
    """启动Web服务"""
    try:
        logger.info(f"正在启动Web服务，端口: {port}, 主机: {host}")
        
        # 检查端口是否被占用
        if not check_port_available(port, host):
            pid = get_port_process(port)
            process_name = get_process_name(pid) if pid else "未知进程"
            
            logger.warning(f"端口 {port} 已被占用！")
            if pid:
                logger.warning(f"占用进程: PID={pid}, 名称={process_name}")
            
            # 如果启用自动关闭
            if auto_kill and pid:
                logger.info(f"正在自动关闭占用端口的进程 {pid} ({process_name})...")
                if kill_process(pid):
                    # 等待端口释放
                    import time
                    time.sleep(1)
                    if check_port_available(port, host):
                        logger.info(f"端口 {port} 已释放，继续启动服务...")
                    else:
                        logger.error(f"端口 {port} 仍未释放，请手动处理")
                        return False
                else:
                    logger.error("无法自动关闭进程，请手动处理")
                    return False
            else:
                # 提示用户
                logger.error("解决方案：")
                logger.error(f"  1. 使用其他端口: python main.py --port 9999")
                logger.error(f"  2. 自动关闭占用进程: python main.py --auto-kill")
                if pid:
                    if sys.platform == 'win32':
                        logger.error(f"  3. 手动结束进程: taskkill /PID {pid} /F")
                    else:
                        logger.error(f"  3. 手动结束进程: kill -9 {pid}")
                return False
        
        import joestock.web.web_service as ws
        import tornado.httpserver
        import tornado.ioloop
        import tornado.options
        
        tornado.options.options.logging = None
        
        app = ws.Application()
        # 若 AI 配置中启用了 Ollama 自动启动，在 Web 服务监听前尝试启动 Ollama 服务
        try:
            from joestock.lib.ai.ollama.service_manager import try_start_ollama_at_startup
            try_start_ollama_at_startup()
        except Exception as e:
            logger.debug("启动时尝试启动 Ollama 跳过: %s", e)
        http_server = tornado.httpserver.HTTPServer(app)
        http_server.listen(port, address=host)
        
        # 构建访问URL
        base_url = f"http://{host}:{port}"
        main_url = f"{base_url}/"
        management_url = f"{base_url}/joestock/data/management"
        
        logger.info("")
        logger.info("=" * 70)
        logger.info(" " * 20 + "joestock 股票系统 Web 服务已启动")
        logger.info("=" * 70)
        logger.info("")
        logger.info("📌 访问地址：")
        logger.info(f"   主页:       {main_url}")
        logger.info(f"   功能介绍:   {base_url}/joestock/introduction")
        logger.info(f"   数据管理:   {management_url}")
        logger.info(f"   股票详情:   {base_url}/stock-data/detail/示例代码")
        logger.info("")
        logger.info("💡 提示：")
        logger.info("   - 按 Ctrl+C 停止服务")
        logger.info("   - 请在浏览器中手动打开上述地址访问")
        logger.info("")
        logger.info("=" * 70)
        logger.info("")
        
        tornado.ioloop.IOLoop.current().start()
    except OSError as e:
        if hasattr(e, 'winerror') and e.winerror == 10048 or 'Address already in use' in str(e):
            logger.error(f"端口 {port} 已被占用！")
            logger.error("解决方案：")
            logger.error(f"  1. 使用其他端口: python main.py --port 9999")
            logger.error(f"  2. 关闭占用端口的程序")
            if sys.platform == 'win32':
                logger.error(f"  3. Windows下查看占用进程: netstat -ano | findstr :{port}")
                logger.error(f"  4. 结束进程: taskkill /PID <进程ID> /F")
            else:
                logger.error(f"  3. Linux/Mac下查看占用进程: lsof -i :{port}")
                logger.error(f"  4. 结束进程: kill -9 <进程ID>")
        else:
            logger.error(f"Web服务启动失败: {e}")
        return False
    except KeyboardInterrupt:
        logger.info("\n正在停止Web服务...")
    except Exception as e:
        logger.error(f"Web服务启动失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='joestock 股票系统主入口程序',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py                    # 启动Web服务（默认端口9988）
  python main.py --port 8080        # 指定端口启动Web服务
  python main.py --auto-kill        # 如果端口被占用，自动关闭占用进程
  python main.py --init-db          # 初始化数据库
  python main.py --check            # 检查系统环境
  python main.py --init-db --start  # 初始化数据库并启动Web服务
        """
    )
    
    parser.add_argument(
        '--port', '-p',
        type=int,
        default=9988,
        help='Web服务端口 (默认: 9988)'
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default='localhost',
        help='Web服务主机地址 (默认: localhost)'
    )
    
    parser.add_argument(
        '--init-db',
        action='store_true',
        help='初始化数据库'
    )
    
    parser.add_argument(
        '--check',
        action='store_true',
        help='检查系统环境（依赖、数据库连接等）'
    )
    
    parser.add_argument(
        '--start',
        action='store_true',
        help='启动Web服务'
    )
    
    parser.add_argument(
        '--no-check-db',
        action='store_true',
        help='启动时不检查数据库连接'
    )
    
    parser.add_argument(
        '--auto-kill',
        action='store_true',
        help='如果端口被占用，自动关闭占用端口的进程'
    )
    
    parser.add_argument(
        '--build-frontend',
        action='store_true',
        help='强制执行 npm run build，构建最新前端资源'
    )
    
    parser.add_argument(
        '--skip-frontend-check',
        action='store_true',
        help='跳过前端构建检查（默认会检测 dist/assets/index.js 是否存在）'
    )
    
    args = parser.parse_args()
    
    # 显示欢迎信息
    logger.info("=" * 60)
    logger.info("joestock 股票系统")
    logger.info("=" * 60)
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 检查模式
    if args.check:
        logger.info("执行系统环境检查...")
        db_ok = check_database() if not args.no_check_db else True
        if db_ok:
            logger.info("系统环境检查通过")
        else:
            logger.warning("系统环境检查未完全通过，但可以继续运行")
        return
    
    # 初始化数据库
    if args.init_db:
        if not init_database():
            logger.error("数据库初始化失败，请检查错误信息")
            sys.exit(1)
    
    # 启动Web服务
    if args.start or (not args.init_db and not args.check):
        # 检查数据库连接（除非明确指定不检查）
        if not args.no_check_db:
            db_ok = check_database()
            if not db_ok:
                logger.warning("数据库连接失败，但继续启动Web服务")
                logger.warning("如果遇到数据库相关错误，请检查数据库配置")
        
        if not ensure_frontend_assets(force_build=args.build_frontend, skip_check=args.skip_frontend_check):
            logger.error("前端资源检查/构建失败，终止启动")
            sys.exit(1)
        
        start_web_service(port=args.port, host=args.host, auto_kill=args.auto_kill)
    else:
        logger.info("未指定启动操作，使用 --start 启动Web服务")


if __name__ == '__main__':
    main()

