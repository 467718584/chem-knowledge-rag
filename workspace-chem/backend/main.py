"""
计算化学知识库问答系统 - 主程序入口
"""
import argparse
import logging
import os
import sys

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crawler import KeinsciCrawler
from cleaner import DataCleaner
from indexer import VectorStore
from scheduler import TaskScheduler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def crawl_and_build():
    """爬取数据并构建索引"""
    logger.info("开始爬取数据并构建索引...")
    
    # 初始化各模块
    crawler = KeinsciCrawler()
    cleaner = DataCleaner()
    indexer = VectorStore()
    
    # 爬取数据
    posts = crawler.crawl_all(max_pages=50)
    logger.info(f"爬取到 {len(posts)} 个帖子")
    
    # 清洗数据
    cleaned_posts = cleaner.batch_clean(posts)
    logger.info(f"清洗后保留 {len(cleaned_posts)} 个帖子")
    
    # 保存原始数据
    crawler.save_posts(cleaned_posts)
    
    # 构建索引
    indexer.build_index(cleaned_posts)
    
    logger.info("索引构建完成!")
    return cleaned_posts


def start_api():
    """启动API服务"""
    import uvicorn
    from api import app
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )


def start_scheduler():
    """启动定时任务"""
    crawler = KeinsciCrawler()
    cleaner = DataCleaner()
    indexer = VectorStore()
    
    scheduler = TaskScheduler(crawler, cleaner, indexer)
    scheduler.start()


def run_server():
    """运行完整服务（API + 定时任务）"""
    from multiprocessing import Process
    
    # 启动API服务
    api_process = Process(target=start_api)
    api_process.daemon = True
    api_process.start()
    
    # 启动定时任务
    scheduler_process = Process(target=start_scheduler)
    scheduler_process.daemon = True
    scheduler_process.start()
    
    logger.info("服务已启动: API(http://localhost:8000), 定时任务(每天0点)")
    
    # 等待
    try:
        api_process.join()
    except KeyboardInterrupt:
        logger.info("服务停止")
        api_process.terminate()
        scheduler_process.terminate()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='计算化学知识库问答系统')
    parser.add_argument('command', choices=['crawl', 'api', 'scheduler', 'server'],
                        help='命令: crawl(爬取并建索引), api(启动API), scheduler(启动定时任务), server(运行完整服务)')
    parser.add_argument('--pages', type=int, default=50, help='爬取页数')
    
    args = parser.parse_args()
    
    if args.command == 'crawl':
        crawler = KeinsciCrawler()
        cleaner = DataCleaner()
        indexer = VectorStore()
        
        posts = crawler.crawl_all(max_pages=args.pages)
        cleaned = cleaner.batch_clean(posts)
        crawler.save_posts(cleaned)
        indexer.build_index(cleaned)
        
    elif args.command == 'api':
        start_api()
        
    elif args.command == 'scheduler':
        start_scheduler()
        
    elif args.command == 'server':
        run_server()
