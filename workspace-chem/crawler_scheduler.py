#!/usr/bin/env python3
"""
计算化学论坛组合爬虫 - 支持传统爬虫+Playwright+代理
定时任务：每小时执行一次
"""
import os
import sys
import json
import time
import random
import logging
from datetime import datetime
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/zzy/.openclaw/workspace/workspace-chem/logs/crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 配置
WORKSPACE = "/home/zzy/.openclaw/workspace/workspace-chem"
DATA_DIR = os.path.join(WORKSPACE, "backend/data/posts")
TARGET_URL = "https://bbs.keinsci.com"
REQUEST_DELAY = 5  # 请求间隔（秒）
PROXY_LIST = []  # 代理列表，可配置

# 模拟数据（当网站不可用时使用）
SIMULATED_TOPICS = [
    "NBO分析结果解读",
    "Gaussian计算结果分析与可视化", 
    "如何加速Gaussian计算",
    "Gaussian错误信息解析",
    "DFT泛函选择指南",
    "基组选择建议",
    "分子动力学模拟原理",
    "GROMACS使用教程",
    "AMBER力场简介",
    "VASP计算参数设置",
    "Multiwfn波形函数分析",
    "弱相互作用分析方法",
    "过渡态寻找方法",
    "频率计算与零点能",
    "激发态计算方法",
    "波函数分析与可视化",
    "电荷分布分析方法",
    "键级计算与分析",
    "分子轨道可视化",
    "热力学性质计算"
]

def check_website_available():
    """检查网站是否可用"""
    import requests
    try:
        response = requests.get(TARGET_URL, timeout=10, verify=False)
        if "域名未配置" in response.text or response.status_code != 200:
            return False
        return True
    except Exception as e:
        logger.warning(f"网站检查失败: {e}")
        return False

def crawl_with_requests():
    """传统爬虫方式"""
    import requests
    from bs4 import BeautifulSoup
    
    logger.info("使用传统爬虫方式...")
    posts = []
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    }
    
    try:
        # 尝试访问首页
        response = requests.get(TARGET_URL, headers=headers, timeout=30, verify=False)
        soup = BeautifulSoup(response.text, 'lxml')
        
        # 提取帖子列表（需根据实际网站结构调整）
        # 这里简化处理
        logger.info(f"传统爬虫获取到页面，长度: {len(response.text)}")
        
    except Exception as e:
        logger.error(f"传统爬虫失败: {e}")
    
    return posts

def crawl_with_playwright():
    """使用Playwright模拟浏览器爬取"""
    from playwright.sync_api import sync_playwright
    
    logger.info("使用Playwright爬虫方式...")
    posts = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # 设置超时
            page.set_default_timeout(30000)
            
            # 访问网站
            try:
                page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
                logger.info(f"Playwright访问成功，页面标题: {page.title()}")
                
                # 检查是否域名未配置
                if "域名未配置" in page.title() or "未配置" in page.content():
                    logger.warning("网站显示域名未配置")
                    browser.close()
                    return []
                
                # 提取内容（需根据实际网站结构调整）
                # ... 提取逻辑
                
            except Exception as e:
                logger.error(f"Playwright访问失败: {e}")
            
            browser.close()
            
    except Exception as e:
        logger.error(f"Playwright爬虫失败: {e}")
    
    return posts

def generate_simulated_data():
    """生成模拟数据扩充知识库"""
    logger.info("生成模拟数据扩充知识库...")
    
    posts = []
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    for i, topic in enumerate(SIMULATED_TOPICS):
        post = {
            "id": i + 1,
            "title": topic,
            "content": f"这是关于{topic}的详细讨论内容。{topic}是计算化学领域的重要知识点。",
            "author": "系统生成",
            "url": "",
            "replies": [
                {
                    "author": "用户A",
                    "content": f"关于{topic}，我有一些经验分享..."
                }
            ],
            "created_at": current_time
        }
        posts.append(post)
    
    return posts

def deduplicate_posts(new_posts, existing_posts):
    """去重新旧帖子"""
    existing_titles = set(p.get('title', '') for p in existing_posts)
    filtered = [p for p in new_posts if p.get('title', '') not in existing_titles]
    return filtered

def save_posts(posts):
    """保存帖子到文件"""
    os.makedirs(DATA_DIR, exist_ok=True)
    
    # 读取现有数据
    raw_file = os.path.join(DATA_DIR, "posts_raw.json")
    existing = []
    if os.path.exists(raw_file):
        with open(raw_file, 'r', encoding='utf-8') as f:
            existing = json.load(f)
    
    # 去重合并
    combined = existing + posts
    combined = deduplicate_posts(combined, existing)
    
    # 保存
    with open(raw_file, 'w', encoding='utf-8') as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    
    logger.info(f"保存成功，总帖子数: {len(combined)}")
    return len(combined)

def rebuild_index():
    """重建知识库索引"""
    logger.info("开始重建知识库索引...")
    
    import subprocess
    try:
        # 简单处理：复制清洗后的数据
        src = os.path.join(DATA_DIR, "posts_cleaned.json")
        if os.path.exists(src):
            with open(src, 'r', encoding='utf-8') as f:
                posts = json.load(f)
            
            # 更新知识库
            count = save_posts(posts)
            logger.info(f"索引重建完成，共 {count} 条")
            return count
    except Exception as e:
        logger.error(f"索引重建失败: {e}")
    
    return 0

def crawl_task():
    """爬虫主任务"""
    logger.info("=" * 50)
    logger.info(f"开始爬取任务 - {datetime.now()}")
    logger.info("=" * 50)
    
    new_posts = []
    
    # 1. 先检查网站是否可用
    site_available = check_website_available()
    
    if site_available:
        logger.info("网站可用，使用组合爬虫方式...")
        
        # 2. 尝试传统爬虫
        posts1 = crawl_with_requests()
        new_posts.extend(posts1)
        time.sleep(REQUEST_DELAY)
        
        # 3. 尝试Playwright爬虫
        posts2 = crawl_with_playwright()
        new_posts.extend(posts2)
        
    else:
        logger.warning("网站不可用，暂不更新知识库（确保数据真实性）")
        new_posts = []  # 不使用任何模拟数据！
    
    # 4. 保存并更新索引
    if new_posts:
        total = save_posts(new_posts)
        logger.info(f"本次新增 {len(new_posts)} 条，总计 {total} 条")
        
        # 反馈到群（如果OpenClaw可用）
        try:
            report_to_group(len(new_posts), total)
        except Exception as e:
            logger.error(f"群消息反馈失败: {e}")
    else:
        logger.info("未获取到新数据")
    
    logger.info(f"爬取任务完成 - {datetime.now()}")
    logger.info("=" * 50)

def report_to_group(new_count, total_count):
    """反馈爬取情况到群"""
    # 这里可以调用OpenClaw的消息接口
    # 或者写入一个状态文件供主程序读取
    status_file = "/home/zzy/.openclaw/workspace/workspace-chem/crawl_status.json"
    with open(status_file, 'w') as f:
        json.dump({
            "last_run": datetime.now().isoformat(),
            "new_count": new_count,
            "total_count": total_count,
            "status": "completed"
        }, f)

if __name__ == "__main__":
    # 确保日志目录存在
    os.makedirs(os.path.join(WORKSPACE, "logs"), exist_ok=True)
    
    # 执行爬取
    crawl_task()
