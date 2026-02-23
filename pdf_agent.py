#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF 智能问答 Agent (增强版)
功能：读取 PDF 文件，使用 OpenAI Function Calling + MCP 工具
版本：2.1 - 结合简单问答和工具调用

========================================
程序执行流程图
========================================

                    ┌─────────────────┐
                    │   开始执行      │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ 加载 PDF 内容   │
                    │ 提取全文文本    │
                    └────────┬────────┘
                             │
                             ▼
              ┌──────────────────────────┐
              │ 接收用户问题            │
              └────────┬─────────────────┘
                             │
              ┌─────────────┴─────────────┐
              │ 判断问题类型              │
              └─────────────┬─────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
  │ 简单事实题  │    │ 需要查页码   │    │ 需要搜索   │
  │ (直接回答)  │    │ (读PDF)     │    │ (搜文件)   │
  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘
         │                   │                   │
         └───────────────────┴───────────────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ 返回答案        │
                    └─────────────────┘

========================================
"""

# ============ 导入模块 ============
import os
import sys
from typing import List, Dict, Any, Optional
from pypdf import PdfReader
from openai import OpenAI
from api_key import SILICONFLOW_API_KEY

# ============ 初始化 LLM 客户端 ============
client = OpenAI(
    api_key=SILICONFLOW_API_KEY,
    base_url="https://api.siliconflow.cn/v1"
)


# ============ 工具定义 (OpenAI Function Calling 格式) ============
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_pdf_pages",
            "description": "读取 PDF 指定页码的内容。当用户问题涉及特定页面时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_page": {"type": "integer", "description": "起始页码，从0开始"},
                    "end_page": {"type": "integer", "description": "结束页码（不含），设为-1表示最后页"}
                },
                "required": ["start_page"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_pdf_info",
            "description": "获取当前加载的 PDF 文件的基本信息（页数、大小等）",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_local_files",
            "description": "搜索本地目录中的文件",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "file_type": {"type": "string", "description": "文件类型，如 pdf, txt, md"}
                },
                "required": ["keyword"]
            }
        }
    }
]


class PDFAgent:
    """
    PDF 问答 Agent - 增强版
    使用 OpenAI Function Calling
    """
    
    def __init__(self, pdf_path: str):
        """
        初始化 Agent
        
        参数:
            pdf_path: PDF 文件路径
        """
        self.pdf_path = pdf_path
        self.pdf_text = ""
        self.pdf_info = {}
        self._load_pdf()
    
    def _load_pdf(self):
        """加载并解析 PDF"""
        try:
            reader = PdfReader(self.pdf_path)
            self.pdf_info = {
                "total_pages": len(reader.pages),
                "file_size": os.path.getsize(self.pdf_path) / 1024,
                "file_name": os.path.basename(self.pdf_path)
            }
            
            # 提取全部文本
            for page in reader.pages:
                self.pdf_text += page.extract_text() or ""
            
            print(f"PDF loaded: {self.pdf_info['total_pages']} pages, {len(self.pdf_text)} chars")
        except Exception as e:
            print(f"Error loading PDF: {e}")
            sys.exit(1)
    
    def _execute_tool(self, tool_name: str, args: dict) -> str:
        """执行工具调用"""
        try:
            if tool_name == "read_pdf_pages":
                reader = PdfReader(self.pdf_path)
                start = args.get("start_page", 0)
                end = args.get("end_page", -1)
                
                if end == -1 or end is None:
                    end = len(reader.pages)
                
                # 边界检查
                start = max(0, min(start, len(reader.pages) - 1))
                end = max(start + 1, min(end, len(reader.pages)))
                
                content = []
                for i in range(start, end):
                    text = reader.pages[i].extract_text()
                    if text:
                        content.append(f"--- 第 {i+1} 页 ---\n{text}")
                
                return "\n".join(content) if content else "未能读取内容"
            
            elif tool_name == "get_pdf_info":
                return f"""PDF 信息:
- 文件名: {self.pdf_info['file_name']}
- 总页数: {self.pdf_info['total_pages']}
- 文件大小: {self.pdf_info['file_size']:.2f} KB
- 文本总长度: {len(self.pdf_text)} 字符"""
            
            elif tool_name == "search_local_files":
                keyword = args.get("keyword", "")
                file_type = args.get("file_type", "pdf")
                
                matches = []
                for root, dirs, files in os.walk("."):
                    dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
                    for f in files:
                        if keyword.lower() in f.lower() and f.endswith(f".{file_type}"):
                            matches.append(os.path.join(root, f))
                
                if matches:
                    return "找到文件:\n" + "\n".join(f"- {m}" for m in matches)
                else:
                    return f"未找到包含 '{keyword}' 的 {file_type} 文件"
            
            return f"未知工具: {tool_name}"
        
        except Exception as e:
            return f"工具执行错误: {str(e)}"
    
    def ask(self, question: str) -> str:
        """
        回答用户问题
        
        参数:
            question: 用户问题
        
        返回:
            str: 回答内容
        """
        # 构建系统提示
        system_prompt = f"""你是一个专业的 PDF 论文问答助手。

当前 PDF 信息:
- 文件名: {self.pdf_info['file_name']}
- 总页数: {self.pdf_info['total_pages']}
- 内容长度: {len(self.pdf_text)} 字符

## 回答策略

1. **如果问题涉及论文概述/总结** - 直接基于你收到的 PDF 内容回答，不需要调用工具

2. **如果问题涉及特定页码/图表** - 使用 read_pdf_pages 工具读取

3. **如果问题涉及文件信息** - 使用 get_pdf_info 工具

4. **如果问题需要查找其他文件** - 使用 search_local_files 工具

请根据问题类型决定是否需要调用工具。如果不需要，直接回答即可。"""

        # 第一次调用：判断是否需要工具
        try:
            response = client.chat.completions.create(
                model="Qwen/Qwen2.5-7B-Instruct",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"PDF 内容:\n{self.pdf_text[:8000]}\n\n用户问题: {question}\n\n请回答。如果需要调用工具，请明确说明。"}
                ],
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=1500
            )
            
            response_message = response.choices[0].message
            
            # 检查是否有工具调用
            if response_message.tool_calls:
                # 执行工具调用
                for tool_call in response_message.tool_calls:
                    tool_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments)
                    
                    print(f"🔧 调用工具: {tool_name}")
                    result = self._execute_tool(tool_name, args)
                    print(f"📄 结果: {result[:200]}...")
                    
                    # 第二次调用：用工具结果生成最终答案
                    response2 = client.chat.completions.create(
                        model="Qwen/Qwen2.5-7B-Instruct",
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": f"PDF 内容:\n{self.pdf_text[:8000]}\n\n用户问题: {question}"},
                            {"role": "assistant", "content": response_message.content},
                            {"role": "tool", "tool_call_id": tool_call.id, "content": result}
                        ],
                        max_tokens=1500
                    )
                    return response2.choices[0].message.content.strip()
            else:
                # 无需工具，直接返回答案
                return response_message.content.strip()
        
        except Exception as e:
            return f"处理问题出错: {str(e)}"


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("Usage: python3 pdf_agent.py <path_to_pdf_file>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file not found at {pdf_path}")
        sys.exit(1)

    print(f"Loading PDF: {pdf_path}...\n")
    agent = PDFAgent(pdf_path)
    
    print("=" * 50)
    print("PDF Agent 已就绪！")
    print("=" * 50)
    print("\n使用方法:")
    print("  - 直接提问，如 '这个论文干了什么'")
    print("  - 问具体页码，如 '第5页讲了什么'")
    print("  - 输入 'exit' 退出")
    print("=" * 50 + "\n")

    while True:
        question = input("Your question (type 'exit' to quit): ")
        if question.lower() == 'exit':
            break
        if not question.strip():
            continue

        print("\n🤔 Thinking...")
        answer = agent.ask(question)
        print(f"\n✅ Answer:\n{answer}\n")


if __name__ == "__main__":
    main()
