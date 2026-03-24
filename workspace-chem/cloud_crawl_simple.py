#!/usr/bin/env python3
"""计算化学论坛爬虫 - 云服务器简化版"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os

TARGET_URL = "http://bbs.keinsci.com"
OUTPUT_FILE = "/home/ubuntu/crawler/data.json"
DELAY = 5  # 请求间隔（秒）

def crawl():
    posts = []
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }
    
    session = requests.Session()
    
    print(f"开始爬取 {TARGET_URL}")
    
    for page in range(1, 21):  # 前20页
        print(f"爬取第 {page} 页...")
        try:
            resp = session.get(f"{TARGET_URL}/forum.php?page={page}", headers=headers, timeout=30)
            print(f"  状态码: {resp.status_code}, 长度: {len(resp.text)}")
            
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 查找帖子链接 - 根据实际页面结构调整
            threads = soup.find_all('a', href=True)
            
            count = 0
            for t in threads:
                title = t.get_text(strip=True)
                href = t.get('href', '')
                
                # 过滤帖子链接
                if 'view' in href.lower() and title and len(title) > 3:
                    posts.append({
                        "title": title,
                        "url": TARGET_URL + "/" + href if href.startswith('/') else href,
                        "content": "",
                    })
                    count += 1
            
            print(f"  找到 {count} 个帖子链接")
            time.sleep(DELAY)
            
        except Exception as e:
            print(f"第{page}页失败: {e}")
    
    # 去重
    seen = set()
    unique = []
    for p in posts:
        if p['title'] not in seen:
            seen.add(p['title'])
            unique.append(p)
    
    # 保存
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(unique, f, ensure_ascii=False, indent=2)
    
    print(f"完成! 共 {len(unique)} 条帖子")
    return len(unique)

if __name__ == "__main__":
    count = crawl()
    print(f"数据已保存到: {OUTPUT_FILE}")
