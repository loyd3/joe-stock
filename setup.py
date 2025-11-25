#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
joestock 股票系统安装配置
"""

from setuptools import setup, find_packages
import os

# 读取 README 文件
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ""

# 读取 requirements.txt
def read_requirements():
    req_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
    if os.path.exists(req_path):
        with open(req_path, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return []

setup(
    name='joestock',
    version='1.0.0',
    description='InStock股票系统 - 量化投资的好帮手',
    long_description=read_readme(),
    long_description_content_type='text/markdown',
    author='joe',
    author_email='',
    url='https://github.com/myhhub/stock',
    packages=find_packages(),
    install_requires=read_requirements(),
    python_requires='>=3.8',
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Financial and Insurance Industry',
        'Topic :: Office/Business :: Financial :: Investment',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    keywords='stock, trading, quantitative, investment, strategy',
    entry_points={
        'console_scripts': [
            'joestock-web=joestock.web.web_service:main',
            'joestock-job=joestock.job.execute_daily_job:main',
            'joestock-export=joestock.job.export_results:main',
        ],
    },
    include_package_data=True,
    zip_safe=False,
)

