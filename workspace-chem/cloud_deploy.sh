#!/bin/bash
# 云服务器爬虫部署脚本
# 在您的云服务器上运行此脚本

# 1. 安装依赖
echo "[1/4] 安装依赖..."
apt update && apt install -y python3 python3-pip
pip3 install requests beautifulsoup4 lxml playwright

# 2. 安装Playwright浏览器
echo "[2/4] 安装Playwright浏览器..."
playwright install chromium

# 3. 创建爬虫目录
echo "[3/4] 创建爬虫目录..."
mkdir -p ~/crawler && cd ~/crawler

# 4. 创建爬虫脚本
cat > ~/crawler/crawl.py << 'EOF'
#!/usr/bin/env python3
"""计算化学论坛爬虫 - 云服务器版"""
import requests
from bs4 import BeautifulSoup
import json
import time
import os
from datetime import datetime

TARGET_URL = "http://bbs.keinsci.com"
OUTPUT_FILE = "/root/crawler/data.json"
DELAY = 5  # 请求间隔（秒）

def crawl():
    posts = []
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    session = requests.Session()
    
    print(f"开始爬取 {TARGET_URL}")
    
    for page in range(1, 21):  # 前20页
        print(f"爬取第 {page} 页...")
        try:
            resp = session.get(f"{TARGET_URL}/forum.php?page={page}", headers=headers, timeout=30)
            soup = BeautifulSoup(resp.text, 'lxml')
            
            # 提取帖子标题和链接 (需根据实际页面调整)
            threads = soup.find_all('a', href=True)
            
            for t in threads:
                title = t.get_text(strip=True)
                href = t.get('href', '')
                
                # 过滤帖子链接
                if 'view' in href and title and len(title) > 3:
                    posts.append({
                        "title": title,
                        "url": TARGET_URL + "/" + href if href.startswith('/') else href,
                        "content": "",
                        "crawl_time": datetime.now().isoformat()
                    })
            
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
EOF

chmod +x ~/crawler/crawl.py

echo "[4/4] 安装完成!"
echo ""
echo "使用方法:"
echo "  cd ~/crawler"
echo "  python3 crawl.py"
echo ""
echo "数据文件: /root/crawler/data.json"
echo "爬取完成后，将data.json下载到本地，然后告诉我文件路径"
