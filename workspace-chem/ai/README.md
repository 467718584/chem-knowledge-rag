# 计算化学知识库问答系统 - AI模块

本目录包含计算化学知识库问答系统的问答模块实现。

## 代码结构

```
ai/
├── __init__.py          # 模块导出
├── prompt_template.py   # 提示词模板
├── rag_answer.py        # RAG问答流程实现
└── example.py           # 使用示例
```

## 关键文件说明

### 1. prompt_template.py
提示词模板模块，定义LLM角色和问答格式。

**主要功能：**
- `SYSTEM_PROMPT`: 系统提示词，定义LLM扮演计算化学专家
- `format_question()`: 格式化用户问题
- `format_context()`: 格式化检索结果为上下文
- `format_answer()`: 格式化最终答案（含来源标注）
- `get_prompt_with_role()`: 构建符合MiniMax API格式的对话

### 2. rag_answer.py
RAG问答流程实现。

**主要类：**
- `FAISSRetriever`: FAISS检索器封装
- `LLMCaller`: LLM调用器封装（对接MiniMax API）
- `RAGPipeline`: RAG问答流水线

**主要方法：**
- `RAGPipeline.answer()`: 回答问题，返回结构化结果
- `RAGPipeline.answer_with_sources()`: 返回格式化的最终答案

### 3. example.py
使用示例和答案格式展示。

## 使用方式

```python
# 导入模块
from ai.rag_answer import RAGPipeline

# 初始化RAG流水线
rag = RAGPipeline()

# 提问
question = "什么是B3LYP泛函？"
result = rag.answer(question)

# 查看结果
print(result["answer"])           # 答案文本
print(result["sources"])          # 来源列表

# 获取格式化答案
formatted_answer = rag.answer_with_sources(question)
print(formatted_answer)
```

## 输出格式

答案包含以下字段：
```python
{
    "question": str,           # 用户问题
    "answer": str,             # LLM生成的答案
    "sources": [               # 来源列表
        {
            "index": int,      # 来源编号
            "title": str,      # 来源标题
            "content": str,    # 内容摘要
            "url": str,        # 原文链接
            "score": float     # 相似度得分
        }
    ],
    "used_rag": bool,          # 是否使用RAG
    "source_count": int        # 来源数量
}
```

## 依赖

- Python 3.x
- faiss-cpu (可选，用于向量检索)
- numpy (可选)

安装依赖：
```bash
pip install faiss-cpu numpy
```

## 后续工作

1. 实现MiniMax API实际调用
2. 接入文本嵌入模型用于向量检索
3. 配置FAISS索引和元数据路径
