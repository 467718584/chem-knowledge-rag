#!/usr/bin/env python3
"""
定时任务启动器 - 每天凌晨增量爬取
"""
import sys
import os
import logging

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """启动定时任务服务"""
    from scheduler import TaskScheduler
    from cleaner import DataCleaner
    from indexer import VectorStore
    
    # 由于crawler模块只有基础Crawler类，这里创建一个简单的模拟crawler
    # 实际使用时需要实现KeinsciCrawler或修改TaskScheduler
    class MockCrawler:
        def crawl_all(self, max_pages=5):
            logger.info(f"MockCrawler: 模拟爬取 {max_pages} 页")
            return []
        
        def save_posts(self, posts):
            logger.info(f"MockCrawler: 保存 {len(posts)} 个帖子")
    
    crawler = MockCrawler()
    cleaner = DataCleaner()
    indexer = VectorStore()
    
    scheduler = TaskScheduler(crawler, cleaner, indexer)
    
    logger.info("定时任务调度器启动，每天凌晨0点执行增量爬取")
    scheduler.start()


if __name__ == '__main__':
    main()
