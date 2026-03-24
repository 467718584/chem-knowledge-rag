"""
FastAPI服务 - 提供问答API接口
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="计算化学知识库问答API",
    description="基于FAISS的知识库问答系统",
    version="1.0.0"
)


# 全局变量存储
vector_store = None


class Question(BaseModel):
    """问题模型"""
    query: str
    top_k: Optional[int] = 5


class Answer(BaseModel):
    """回答模型"""
    answer: str
    sources: List[dict]
    confidence: float


class IndexStats(BaseModel):
    """索引统计"""
    document_count: int
    dimension: int
    model: str


@app.on_event("startup")
async def startup_event():
    """启动时加载索引"""
    global vector_store
    
    from indexer import VectorStore
    
    base_dir = "/home/zzy/.openclaw/workspace/workspace-chem/backend"
    index_dir = os.path.join(base_dir, "data", "vector_store")
    
    vector_store = VectorStore(index_dir=index_dir)
    
    # 尝试加载已有索引
    if os.path.exists(os.path.join(index_dir, "knowledge.index")):
        vector_store.load_index()
        logger.info(f"索引已加载: {vector_store.get_stats()}")
    else:
        logger.warning("索引文件不存在，请先运行爬取和索引构建")


@app.get("/")
async def root():
    """根路径"""
    return {"message": "计算化学知识库问答API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """健康检查"""
    stats = vector_store.get_stats() if vector_store else {}
    return {
        "status": "healthy",
        "index_loaded": vector_store is not None,
        "stats": stats
    }


@app.post("/ask", response_model=Answer)
async def ask_question(question: Question):
    """问答接口"""
    if not vector_store:
        raise HTTPException(status_code=503, detail="索引未加载")
    
    try:
        results = vector_store.search(
            question.query, 
            top_k=question.top_k or 5
        )
        
        if not results:
            return Answer(
                answer="抱歉，知识库中没有找到相关内容。",
                sources=[],
                confidence=0.0
            )
        
        # 整理结果
        sources = []
        for r in results:
            sources.append({
                'title': r['metadata'].get('title', ''),
                'url': r['metadata'].get('url', ''),
                'content': r['text'][:200] + '...' if len(r['text']) > 200 else r['text'],
                'score': r['score']
            })
        
        # 简单拼接答案（实际可用LLM优化）
        answer_text = "\n\n".join([
            f"相关段落 {i+1} (相似度: {r['score']:.2f}):\n{r['text'][:300]}..."
            for i, r in enumerate(results[:3])
        ])
        
        confidence = results[0]['score'] if results else 0.0
        
        return Answer(
            answer=answer_text,
            sources=sources,
            confidence=confidence
        )
        
    except Exception as e:
        logger.error(f"问答失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats", response_model=IndexStats)
async def get_stats():
    """获取索引统计信息"""
    if not vector_store:
        raise HTTPException(status_code=503, detail="索引未加载")
    
    stats = vector_store.get_stats()
    return IndexStats(**stats)


@app.post("/rebuild")
async def rebuild_index():
    """重建索引接口（手动触发）"""
    global vector_store
    
    try:
        from crawler import KeinsciCrawler
        from cleaner import DataCleaner
        
        crawler = KeinsciCrawler()
        cleaner = DataCleaner()
        
        # 爬取数据
        posts = crawler.crawl_all(max_pages=20)
        cleaned = cleaner.batch_clean(posts)
        
        # 重建索引
        vector_store = VectorStore()
        vector_store.build_index(cleaned)
        
        return {"message": "索引重建完成", "count": len(cleaned)}
        
    except Exception as e:
        logger.error(f"索引重建失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
