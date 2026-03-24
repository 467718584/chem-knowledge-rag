"""
配置模块 - Configuration
计算化学知识库问答系统
"""

import os

# 基础路径
BASE_DIR = "/home/zzy/.openclaw/workspace/workspace-chem"

# 数据路径
DATA_DIR = os.path.join(BASE_DIR, "data")
INDEX_DIR = os.path.join(DATA_DIR, "index")
DOCS_DIR = os.path.join(DATA_DIR, "documents")

# 模型配置
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
EMBEDDING_DIMENSION = 512

# 索引配置
INDEX_TYPE = "flat_ip"  # flat_ip 或 ivf_flat
IVF_NLIST = 100  # IVF索引的聚类数

# 分块配置
CHUNK_SIZE = 512  # 块大小（字符数）
CHUNK_OVERLAP = 50  # 块重叠字符数

# 检索配置
DEFAULT_TOP_K = 5
MIN_SCORE_THRESHOLD = 0.3
RERANK_ENABLED = True

# 创建必要目录
os.makedirs(INDEX_DIR, exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)
