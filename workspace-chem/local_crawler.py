#!/usr/bin/env python3
"""
本地爬虫脚本 - 在可访问网站的电脑上运行
运行后将 data.json 文件复制到服务器
"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os
from playwright.sync_api import sync_playwright

# 配置
TARGET_URL = "http://bbs.keinsci.com"
OUTPUT_FILE = "keinsci_data.json"
REQUEST_DELAY = 3  # 秒

def crawl_with_playwright():
    """使用Playwright爬取"""
    posts = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # 可以看到浏览器
        page = browser.new_page()
        
        try:
            # 访问首页/论坛列表
            page.goto(f"{TARGET_URL}/forum.php", timeout=30000)
            time.sleep(2)
            
            # 获取板块链接
            forums = page.query_selector_all("div.bbs[href], a[href*='forum']")
            print(f"找到 {len(forums)} 个板块")
            
            # 简化：直接遍历前几页帖子
            for page_num in range(1, 6):  # 前5页
                print(f"爬取第 {page_num} 页...")
                page.goto(f"{TARGET_URL}/forum.php?page={page_num}", timeout=30000)
                time.sleep(REQUEST_DELAY)
                
                # 获取帖子链接
                threads = page.query_selector_all("a[href*='view']")
                
                for thread in threads[:20]:  # 每页取20个
                    try:
                        title = thread.inner_text()
                        url = thread.get_attribute("href")
                        
                        if title and url:
                            # 访问帖子详情
                            thread.goto(f"{TARGET_URL}/{url}", timeout=30000)
                            time.sleep(REQUEST_DELAY)
                            
                            content_elem = page.query_selector("div.content, td.t_msg")
                            content = content_elem.inner_text() if content_elem else ""
                            
                            posts.append({
                                "title": title,
                                "url": f"{TARGET_URL}/{url}",
                                "content": content[:2000]  # 限制长度
                            })
                            
                            print(f"  - {title[:30]}")
                            
                    except Exception as e:
                        print(f"  错误: {e}")
                        continue
            
        except Exception as e:
            print(f"爬取失败: {e}")
        
        browser.close()
    
    return posts

def crawl_simple():
    """简单版 - 论坛帖子列表"""
    posts = []
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    session = requests.Session()
    
    # 爬取前10页
    for page in range(1, 11):
        print(f"爬取第 {page} 页...")
        try:
            resp = session.get(f"{TARGET_URL}/forum.php?page={page}", headers=headers, timeout=30)
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 提取帖子（需根据实际页面结构调整）
            # 这里需要根据实际网页结构修改
            items = soup.select("tbody[id^='normalthread'] a.xs1")
            
            for item in items:
                title = item.get_text(strip=True)
                if title and len(title) > 5:
                    posts.append({
                        "title": title,
                        "url": TARGET_URL,
                        "content": ""
                    })
            
            time.sleep(REQUEST_DELAY)
            
        except Exception as e:
            print(f"第{page}页失败: {e}")
    
    # 去重
    seen = set()
    unique_posts = []
    for p in posts:
        if p['title'] not in seen:
            seen.add(p['title'])
            unique_posts.append(p)
    
    return unique_posts

if __name__ == "__main__":
    print("=" * 50)
    print("计算化学论坛爬虫")
    print("=" * 50)
    
    # 选择爬取方式
    print("1. 简单模式 (requests)")
    print("2. 浏览器模式 (Playwright)")
    choice = input("选择模式 [1/2]: ").strip()
    
    if choice == "2":
        posts = crawl_with_playwright()
    else:
        posts = crawl_simple()
    
    # 保存
    print(f"\n共爬取 {len(posts)} 条帖子")
    
    if posts:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(posts, f, ensure_ascii=False, indent=2)
        print(f"已保存到 {OUTPUT_FILE}")
        print("将文件复制到服务器: /home/zzy/.openclaw/workspace/workspace-chem/backend/data/posts/")
    else:
        print("未获取到数据，请检查网络连接")
