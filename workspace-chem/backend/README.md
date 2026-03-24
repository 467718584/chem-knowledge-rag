# 计算化学知识库问答系统 - 后端

基于 bbs.keinsci.com 论坛的问答系统后端，使用 FAISS 向量数据库存储知识库。

## 项目结构

```
backend/
├── crawler/          # 爬虫模块
│   └── __init__.py   # 论坛帖子爬取
├── cleaner/          # 数据清洗模块
│   └── __init__.py   # HTML标签、广告内容处理
├── indexer/          # FAISS索引构建
│   └── __init__.py   # 文本向量化存储
├── scheduler/        # 定时任务
│   └── __init__.py   # APScheduler增量爬取
├── api/              # FastAPI服务
│   └── __init__.py   # 问答API接口
├── main.py           # 主程序入口
├── requirements.txt  # 依赖
└── README.md         # 本文档
```

## 快速开始

### 1. 安装依赖

```bash
cd /home/zzy/.openclaw/workspace/workspace-chem/backend
pip install -r requirements.txt
```

### 2. 首次运行 - 爬取数据并构建索引

```bash
python main.py crawl --pages 50
```

### 3. 启动API服务

```bash
python main.py api
```

服务将在 http://localhost:8000 启动

### 4. 启动定时任务（增量爬取）

```bash
python main.py scheduler
```

每天凌晨0点自动执行增量爬取

### 5. 一键启动完整服务

```bash
python main.py server
```

## API接口

### 问答接口

```bash
POST /ask
{
  "query": "如何用Gaussian进行几何优化?",
  "top_k": 5
}
```

响应:
```json
{
  "answer": "相关段落1 (相似度: 0.85):\n...",
  "sources": [
    {
      "title": "Gaussian使用教程",
      "url": "https://bbs.keinsci.com/...",
      "content": "...",
      "score": 0.85
    }
  ],
  "confidence": 0.85
}
```

### 其他接口

- `GET /` - 根路径
- `GET /health` - 健康检查
- `GET /stats` - 索引统计
- `POST /rebuild` - 手动重建索引

## 配置说明

### 修改存储路径

在代码中修改以下变量：
- `crawler/output_dir` - 原始数据存储路径
- `indexer.index_dir` - 向量索引存储路径

### 修改爬取配置

- `crawler.max_pages` - 最大爬取页数
- `crawler.delay` - 请求间隔(秒)

### 修改嵌入模型

在 `VectorStore` 初始化时指定:
```python
indexer = VectorStore(model_name="bge-base-zh-v1.5")
```

## 技术栈

- **爬虫**: requests + BeautifulSoup
- **向量数据库**: FAISS
- **嵌入模型**: bge-small-zh-v1.5 (sentence-transformers)
- **定时任务**: APScheduler
- **API**: FastAPI + Uvicorn

## 注意事项

1. 首次运行需要下载嵌入模型（约100MB）
2. 爬虫会占用较多带宽，请合理设置请求间隔
3. 索引文件会随数据增长，建议定期清理旧数据

## License

MIT
