# 计算化学知识库问答系统 (Chem-Knowledge-RAG)

基于计算化学专业论坛 bbs.keinsci.com 的 RAG 问答系统，支持爬虫采集、知识库构建与本地大模型问答。

## 🔗 在线文档

- [需求分析](./docs/需求分析.md)
- [产品需求文档 (PRD)](./docs/PRD.md)
- [概要设计](./docs/概要设计.md)
- [详细设计](./docs/详细设计.md)

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         整体架构                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐                 │
│   │  爬虫模块  │ → │ 知识库   │ → │ 问答模块  │                 │
│   │  (crawler)│    │(vector) │    │ (RAG)   │                 │
│   └──────────┘    └──────────┘    └──────────┘                 │
│        ↓               ↓               ↓                       │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐                 │
│   │ 定时调度  │    │ ChromaDB │    │ Ollama   │                 │
│   │(scheduler)│   │ /FAISS  │    │(本地LLM) │                 │
│   └──────────┘    └──────────┘    └──────────┘                 │
│                                                 ↑               │
│                                    ┌──────────┐  │              │
│                                    │ 飞书群聊  │←─┘              │
│                                    │(OpenClaw)│                 │
│                                    └──────────┘                 │
└─────────────────────────────────────────────────────────────────┘
```

## 📦 技术栈

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 爬虫 | requests + BeautifulSoup / Scrapy | 论坛数据采集 |
| 知识库 | ChromaDB / FAISS | 向量存储与检索 |
| Embedding | bge-small-zh / bge-m3 | 文本向量化（支持中文） |
| 大模型 | Ollama + Qwen2.5 | 本地 LLM（最低 6GB 显存） |
| 定时任务 | APScheduler / cron | 增量爬取调度 |
| API 服务 | FastAPI + Uvicorn | 问答接口暴露 |
| 群聊集成 | OpenClaw | 飞书群聊问答入口 |

## 🚀 快速开始

### 环境要求

- **Python**: 3.9+
- **GPU**: 6GB+ 显存（GTX 1060 6G / RTX 3050 及以上）
- **内存**: 16GB+
- **磁盘**: 20GB+

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 Ollama（本地大模型）

```bash
# 安装 Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 下载模型（最低配置）
ollama pull qwen2.5:1.5b        # 问答模型 ~3GB
ollama pull bge-small-zh        # 中文Embedding ~500MB

# 验证
ollama list
```

### 3. 首次运行 - 爬取数据并构建索引

```bash
# 爬取论坛帖子（示例：50页）
python main.py crawl --pages 50

# 构建向量索引
python main.py build-index
```

### 4. 启动服务

```bash
# 启动 API 服务
python main.py api
# 服务地址: http://localhost:8000

# 或一键启动完整服务（含定时任务）
python main.py server
```

### 5. 定时增量爬取

```bash
# 每天凌晨自动增量更新
python main.py scheduler

# 或通过 cron
0 2 * * * python /path/to/main.py crawl --incremental
```

## 📂 项目结构

```
workspace-chem/
├── docs/                      # 项目文档
│   ├── 需求分析.md            # 需求分析文档
│   ├── PRD.md                 # 产品需求文档
│   ├── 概要设计.md            # 概要设计文档
│   └── 详细设计.md            # 详细设计文档
├── backend/                   # 后端源码
│   ├── crawler/              # 爬虫模块
│   ├── cleaner/               # 数据清洗模块
│   ├── indexer/               # 向量索引模块
│   ├── scheduler/             # 定时任务模块
│   ├── api/                   # FastAPI 服务
│   └── main.py                # 程序入口
├── ai/                        # AI/RAG 相关
├── algorithm/                 # 算法模块
├── data/                      # 原始数据存储
├── tests/                     # 测试用例
├── main.py                    # 主程序入口（顶层）
├── crawl_*.py                 # 爬虫脚本（历史版本）
├── build_vector_store.py      # 向量库构建
├── build_tfidf.py             # TF-IDF 构建
├── cloud_crawl_simple.py      # 云端爬虫
├── cloud_deploy.sh            # 云端部署脚本
├── setup_cron.sh              # 定时任务设置
├── requirements.txt           # Python 依赖
└── README.md                  # 本文档
```

## 🔌 API 接口

### 问答接口

```bash
POST /ask
Content-Type: application/json

{
  "query": "如何优化DFT计算参数？",
  "top_k": 5
}
```

**响应示例：**

```json
{
  "answer": "根据检索结果，优化DFT计算参数主要考虑以下几个方面：\n\n1. 基组选择...\n2. 泛函选择...",
  "sources": [
    {
      "title": "DFT计算中的基组选择",
      "url": "https://bbs.keinsci.com/t/xxx",
      "content": "原文摘要...",
      "score": 0.89
    }
  ],
  "confidence": 0.85,
  "model": "qwen2.5:1.5b"
}
```

### 其他接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| GET | `/stats` | 索引统计 |
| POST | `/rebuild` | 手动重建索引 |

## 💡 本地部署配置（最低显存）

详见 [详细设计文档](./docs/详细设计.md#54-本地部署配置)

| 组件 | 模型 | 显存 |
|------|------|------|
| LLM | Qwen2.5-1.5B | ~3GB |
| Embedding | bge-small-zh | ~500MB |
| 向量库 | ChromaDB（嵌入式） | <100MB |
| **总计** | | **~4GB** |

## 📖 文档导航

| 文档 | 内容 |
|------|------|
| [需求分析](./docs/需求分析.md) | 项目背景、功能需求、数据需求、边界约束 |
| [PRD](./docs/PRD.md) | 产品目标、功能详设、交互原型、开发计划 |
| [概要设计](./docs/概要设计.md) | 系统架构、模块划分、接口设计、技术选型 |
| [详细设计](./docs/详细设计.md) | 各模块详细设计、数据库设计、部署方案 |

## 🔧 常见问题

**Q: 显存不够怎么办？**
A: 可使用纯 CPU 模式运行（速度较慢），或选择更小的量化模型。

**Q: 如何添加新的数据源？**
A: 在 `backend/crawler/` 下新增爬虫类，继承基础爬虫接口即可。

**Q: 知识库多久更新一次？**
A: 默认每天凌晨增量更新，可通过 `setup_cron.sh` 自定义频率。

## 📄 License

MIT License
