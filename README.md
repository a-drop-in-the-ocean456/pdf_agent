# PDF 智能问答 Agent

一个基于大语言模型的 PDF 论文智能问答系统，支持两种实现方式：
1. **Function Calling 版本** - 使用 OpenAI Function Calling
2. **MCP 版本** - 使用官方 Model Context Protocol

## 功能特性

- 📄 **PDF 加载与解析** - 自动提取 PDF 全文文本
- 💬 **智能问答** - 理解用户问题并给出准确答案
- 🔧 **工具调用** - 自动判断问题类型并调用相应工具
- 🔍 **关键词搜索** - 在 PDF 中搜索相关内容
- 📑 **页面读取** - 读取指定页码的内容
- 📊 **信息获取** - 获取 PDF 基本信息（页数、大小等）

## 系统架构

### Function Calling 版本 (pdf_agent.py)

```
用户问题 → LLM 判断 → 是否需要工具？
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
    直接回答                调用工具
        │                       │
        └───────────┬───────────┘
                    ▼
               返回答案
```

### MCP 版本 (pdf_agent_mcp.py)

```
┌─────────────┐     MCP      ┌─────────────┐
│   LLM/Agent │◄────────────►│ MCP Server  │
│  (Client)   │   Protocol   │ (PDF Tools) │
└─────────────┘              └─────────────┘
```

## 环境配置

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

编辑 `api_key.py` 文件，填入您的 SiliconFlow API 密钥：

```python
SILICONFLOW_API_KEY = "your-api-key-here"
```

获取 API 密钥：[SiliconFlow 官网](https://siliconflow.cn)

## 使用方法

### Function Calling 版本

```bash
python pdf_agent.py <pdf_file>
```

示例：
```bash
python pdf_agent.py paper.pdf
```

### MCP 版本

```bash
python pdf_agent_mcp.py <pdf_file>
```

示例：
```bash
python pdf_agent_mcp.py paper.pdf
```

## 交互示例

```
==================================================
PDF Agent 已就绪！
==================================================

使用方法:
  - 直接提问，如 '这个论文干了什么'
  - 问具体页码，如 '第5页讲了什么'
  - 输入 'exit' 退出
==================================================

Your question (type 'exit' to quit): 这篇论文的主要内容是什么？
🤔 Thinking...

✅ Answer:
这篇论文主要研究了...

Your question (type 'exit' to quit): 搜索 transformer
🔍 搜索关键词: transformer
✅ Answer:
在 PDF 中找到 'transformer' 的位置:
第 15 行: We propose a new network architecture transformer...
第 32 行: Unlike RNNs, transformer uses only attention...

Your question (type 'exit' to quit): exit
```

## 可用工具

### Function Calling 版本

| 工具名称 | 功能描述 |
|---------|---------|
| `read_pdf_pages` | 读取指定页码的内容 |
| `get_pdf_info` | 获取 PDF 基本信息 |
| `search_local_files` | 搜索本地目录中的文件 |

### MCP 版本

| 工具名称 | 功能描述 |
|---------|---------|
| `read_pdf_pages` | 读取指定页码的内容 |
| `search_pdf` | 在 PDF 中搜索关键词 |
| `get_pdf_summary` | 获取 PDF 摘要信息 |

## 项目结构

```
论文agent/
├── pdf_agent.py         # Function Calling 版本
├── pdf_agent_mcp.py     # MCP 版本
├── api_key.py           # API 密钥配置
├── requirements.txt     # Python 依赖
├── .gitignore           # Git 忽略配置
└── 2510.25140v2.pdf     # 测试用 PDF 文件
```

## 技术栈

- **Python 3.8+**
- **pypdf** - PDF 解析
- **openai** - OpenAI 兼容 API 客户端
- **mcp** - Model Context Protocol
- **SiliconFlow** - LLM API 提供商
- **Qwen2.5-7B-Instruct** - 阿里通义千问大语言模型（70亿参数）

## 版本历史

- **v2.1** - MCP 版本发布，支持官方 MCP 协议
- **v2.0** - Function Calling 版本，增强工具调用能力
- **v1.0** - 基础版本

## 注意事项

⚠️ **安全警告**：
- `api_key.py` 包含敏感 API 密钥，请勿提交到 GitHub
- 已配置 `.gitignore` 防止意外提交
- 建议使用环境变量管理密钥

## MCP 版本相对于 Function Calling 版本的优势

| 特性 | MCP 版本 | Function Calling 版本 |
|------|---------|----------------------|
| **标准化程度** | ✅ 官方标准协议 | 厂商特定实现 |
| **工具描述** | ✅ Manifest 声明式 | 代码内隐式定义 |
| **扩展性** | ✅ 跨平台、跨语言 | 绑定特定 API |
| **工具数量** | ✅ 3个（搜索、摘要、页面） | 3个（文件搜索、页面、信息） |
| **搜索能力** | ✅ PDF 内搜索 | 无 |
| **代码结构** | ✅ Server/Client 分离 | 单一 Agent 类 |
| **协议开销** | 较高 | 较低 |
| **实现复杂度** | 较高 | 较低 |

### MCP 版本的核心优势

1. **标准化协议** - MCP 是 Anthropic 推出的官方标准，被广泛采用
2. **可发现性** - Agent 可以通过 Manifest 自动发现可用工具
3. **可扩展性** - 易于添加新工具和新功能
4. **解耦设计** - Server 和 Client 分离，便于维护和测试
5. **搜索功能** - 支持 PDF 全文搜索，快速定位内容

### 何时选择

- **选择 MCP 版本**：需要标准化、可扩展性、搜索功能
- **选择 Function Calling 版本**：简单场景、性能优先、快速原型

## 常见问题

### Q: pdf_agent_mcp.py 使用什么模型？需要 API 密钥吗？

**A:** 是的，需要 API 密钥。代码中使用的是 **Qwen/Qwen2.5-7B-Instruct** 模型，通过 **SiliconFlow** API 调用。

查看 [`api_key.py`](api_key.py:7)：
```python
SILICONFLOW_API_KEY = "sk-wylalnrjilbleanbgrwvjpbdpujdklvfnfdsfuwcdcfsrjor"
```

查看 [`pdf_agent_mcp.py`](pdf_agent_mcp.py:273) 中的模型调用：
```python
response = self.client.chat.completions.create(
    model="Qwen/Qwen2.5-7B-Instruct",
    ...
)
```

### 如何获取 API 密钥

1. 访问 [SiliconFlow 官网](https://siliconflow.cn)
2. 注册账号
3. 在个人中心获取 API Key
4. 编辑 `api_key.py` 替换为您自己的密钥

## 许可证

MIT License
