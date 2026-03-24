"""
定时任务调度器 - 每天凌晨执行增量爬取
"""
import logging
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaskScheduler:
    """定时任务调度器"""
    
    def __init__(self, crawler, cleaner, indexer):
        self.crawler = crawler
        self.cleaner = cleaner
        self.indexer = indexer
        self.scheduler = BlockingScheduler()
        
        # 注册任务
        self.scheduler.add_job(
            self.run_incremental_crawl,
            CronTrigger(hour=0, minute=0),  # 每天凌晨0点
            id='incremental_crawl',
            name='增量爬取任务',
            replace_existing=True
        )
    
    def run_incremental_crawl(self):
        """执行增量爬取任务"""
        logger.info(f"开始执行增量爬取任务: {datetime.now()}")
        
        try:
            # 1. 爬取最新帖子
            posts = self.crawler.crawl_all(max_pages=5)
            logger.info(f"爬取到 {len(posts)} 个帖子")
            
            # 2. 清洗数据
            cleaned_posts = self.cleaner.batch_clean(posts)
            logger.info(f"清洗后保留 {len(cleaned_posts)} 个帖子")
            
            # 3. 更新索引
            # 加载现有索引
            existing_loaded = self.indexer.load_index()
            
            if existing_loaded:
                # 增量添加新文档
                for post in cleaned_posts:
                    self.indexer.documents.append(
                        f"{post.get('title', '')} {post.get('content', '')}"
                    )
                    self.indexer.metadata.append(post)
                
                # 重新构建索引
                embeddings = self.indexer._encode(self.indexer.documents)
                if self.indexer.index:
                    self.indexer.index.reset()
                    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
                    self.indexer.index.add(embeddings)
            else:
                # 全新构建
                self.indexer.build_index(cleaned_posts)
            
            # 保存索引
            self.indexer.save_index()
            logger.info("索引更新完成")
            
        except Exception as e:
            logger.error(f"增量爬取任务失败: {e}")
            raise
    
    def run_full_rebuild(self):
        """完整重建索引"""
        logger.info(f"开始完整重建索引: {datetime.now()}")
        
        try:
            # 1. 爬取所有帖子
            posts = self.crawler.crawl_all(max_pages=50)
            logger.info(f"爬取到 {len(posts)} 个帖子")
            
            # 2. 清洗数据
            cleaned_posts = self.cleaner.batch_clean(posts)
            logger.info(f"清洗后保留 {len(cleaned_posts)} 个帖子")
            
            # 3. 保存原始数据
            self.crawler.save_posts(cleaned_posts)
            
            # 4. 构建索引
            self.indexer.build_index(cleaned_posts)
            logger.info("索引重建完成")
            
        except Exception as e:
            logger.error(f"索引重建失败: {e}")
            raise
    
    def start(self):
        """启动调度器"""
        logger.info("定时任务调度器启动")
        self.scheduler.start()
    
    def start_in_background(self):
        """后台启动调度器"""
        from multiprocessing import Process
        
        def run():
            self.scheduler.start()
        
        p = Process(target=run)
        p.daemon = True
        p.start()
        logger.info("调度器已在后台启动")
        return p
    
    def stop(self):
        """停止调度器"""
        self.scheduler.shutdown()
        logger.info("调度器已停止")


if __name__ == '__main__':
    import numpy as np
    
    from crawler import KeinsciCrawler
    from cleaner import DataCleaner
    from indexer import VectorStore
    
    crawler = KeinsciCrawler()
    cleaner = DataCleaner()
    indexer = VectorStore()
    
    scheduler = TaskScheduler(crawler, cleaner, indexer)
    
    # 测试运行一次完整重建
    scheduler.run_full_rebuild()
