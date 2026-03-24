#!/usr/bin/env python3
"""
计算化学论坛爬虫 - 本地版
在您能访问网站的电脑上运行
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os
from datetime import datetime

# ==================== 配置 ====================
TARGET_URL = "http://bbs.keinsci.com"
OUTPUT_FILE = "keinsci_data.json"
DELAY = 3  # 请求间隔（秒）
MAX_PAGES = 50  # 爬取前N页
# ===========================================

def get_session():
    """创建会话"""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
    })
    return session

def extract_forum_links(soup):
    """从首页提取板块链接"""
    links = []
    # 方法1: 查找板块链接
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        if 'forum' in href and 'list' in href and text:
            links.append({'title': text, 'url': href})
    return links

def extract_thread_links(soup):
    """从列表页提取帖子链接"""
    threads = []
    # 方法1: 查找包含view的链接
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        if 'view' in href.lower() and text and len(text) > 5:
            threads.append({'title': text, 'url': href})
    return threads

def crawl_forums(session):
    """爬取所有板块"""
    print(f"\n[1] 访问首页获取板块列表...")
    try:
        resp = session.get(f"{TARGET_URL}/forum.php", timeout=30)
        print(f"    状态: {resp.status_code}")
        
        soup = BeautifulSoup(resp.text, 'lxml')
        forums = extract_forum_links(soup)
        print(f"    发现 {len(forums)} 个板块")
        
        return forums[:10]  # 取前10个板块
    except Exception as e:
        print(f"    错误: {e}")
        return []

def crawl_forum_threads(session, forum_url, forum_name):
    """爬取单个板块的帖子"""
    threads = []
    for page in range(1, 6):  # 每个板块爬5页
        try:
            url = f"{TARGET_URL}/{forum_url}&page={page}" if '&' in forum_url else f"{TARGET_URL}/{forum_url}?page={page}"
            resp = session.get(url, timeout=30)
            
            soup = BeautifulSoup(resp.text, 'lxml')
            page_threads = extract_thread_links(soup)
            threads.extend(page_threads)
            
            print(f"    {forum_name} 第{page}页: {len(page_threads)} 个帖子")
            time.sleep(DELAY)
            
        except Exception as e:
            print(f"    {forum_name} 第{page}页失败: {e}")
    
    return threads

def crawl_all_threads(session, max_pages=50):
    """爬取所有帖子列表"""
    all_threads = []
    
    print(f"\n[2] 爬取帖子列表 (共{max_pages}页)...")
    
    for page in range(1, max_pages + 1):
        try:
            url = f"{TARGET_URL}/forum.php?page={page}"
            resp = session.get(url, timeout=30)
            
            soup = BeautifulSoup(resp.text, 'lxml')
            threads = extract_thread_links(soup)
            all_threads.extend(threads)
            
            print(f"    第{page}页: 获取 {len(threads)} 个帖子")
            
            if page % 10 == 0:
                print(f"    [进度: {page}/{max_pages} 页]")
            
            time.sleep(DELAY)
            
        except Exception as e:
            print(f"    第{page}页失败: {e}")
            time.sleep(DELAY * 2)
    
    return all_threads

def deduplicate(threads):
    """去重"""
    seen = set()
    unique = []
    for t in threads:
        if t['title'] not in seen:
            seen.add(t['title'])
            unique.append({
                'title': t['title'],
                'url': t['url'] if t['url'].startswith('http') else TARGET_URL + '/' + t['url'],
                'crawl_time': datetime.now().isoformat()
            })
    return unique

def save_data(threads):
    """保存数据"""
    os.makedirs(os.path.dirname(OUTPUT_FILE) if os.path.dirname(OUTPUT_FILE) else '.', exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(threads, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] 数据已保存到: {OUTPUT_FILE}")

def main():
    print("=" * 60)
    print("计算化学论坛爬虫 - 本地版")
    print("=" * 60)
    print(f"目标网站: {TARGET_URL}")
    print(f"输出文件: {OUTPUT_FILE}")
    print(f"请求间隔: {DELAY}秒")
    print("=" * 60)
    
    # 创建会话
    session = get_session()
    
    # 测试连接
    print("\n[测试连接]...")
    try:
        resp = session.get(TARGET_URL, timeout=30)
        print(f"    连接成功! 状态码: {resp.status_code}")
    except Exception as e:
        print(f"    连接失败: {e}")
        return
    
    # 爬取帖子
    threads = crawl_all_threads(session, MAX_PAGES)
    
    # 去重
    print(f"\n[3] 去重处理...")
    unique_threads = deduplicate(threads)
    print(f"    原始: {len(threads)} -> 去重后: {len(unique_threads)}")
    
    # 保存
    save_data(unique_threads)
    
    print("\n" + "=" * 60)
    print("爬取完成!")
    print("=" * 60)
    print(f"\n下一步:")
    print(f"1. 将 {OUTPUT_FILE} 上传到服务器")
    print(f"2. 或告诉我文件路径，我帮您下载")

if __name__ == "__main__":
    main()
