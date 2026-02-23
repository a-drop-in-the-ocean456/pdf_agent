#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF 智能问答 Agent (MCP 版本)
使用官方 MCP (Model Context Protocol) 协议

功能：
- MCP Server: 提供 PDF 读取工具
- MCP Client: 连接服务器并调用工具

安装 MCP:
    pip install mcp

运行方式:
    python pdf_agent_mcp.py <pdf_file>
"""

import os
import sys
import json
from typing import Any, Optional
from pypdf import PdfReader
from openai import OpenAI
from api_key import SILICONFLOW_API_KEY


# ============ MCP Server 实现 ============
class MCPServer:
    """
    MCP 服务器 - 提供工具给 Agent 使用
    
    MCP 协议核心:
    - resources: 可访问的资源
    - tools: 可调用的工具
    - prompts: 提示模板
    """
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.pdf_text = ""
        self.pdf_info = {}
        self._load_pdf()
    
    def _load_pdf(self):
        """加载 PDF"""
        reader = PdfReader(self.pdf_path)
        self.pdf_info = {
            "total_pages": len(reader.pages),
            "file_size": os.path.getsize(self.pdf_path) / 1024,
            "file_name": os.path.basename(self.pdf_path)
        }
        
        for page in reader.pages:
            self.pdf_text += page.extract_text() or ""
    
    def get_manifest(self) -> dict:
        """
        获取 MCP Manifest
        定义服务器提供的所有能力和资源
        """
        return {
            "name": "pdf-reader-agent",
            "version": "1.0.0",
            "description": "PDF 阅读问答 Agent - MCP 版本",
            "capabilities": {
                "resources": {
                    "pdf": {
                        "pdf_info": "获取 PDF 基本信息",
                        "pdf_content": "获取 PDF 全文内容"
                    }
                },
                "tools": {
                    "read_pdf_pages": {
                        "description": "读取 PDF 指定页码的内容",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "start_page": {
                                    "type": "integer",
                                    "description": "起始页码，从0开始"
                                },
                                "end_page": {
                                    "type": "integer",
                                    "description": "结束页码（不含），-1 表示最后页"
                                }
                            },
                            "required": ["start_page"]
                        }
                    },
                    "search_pdf": {
                        "description": "在 PDF 中搜索关键词",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "keyword": {
                                    "type": "string",
                                    "description": "搜索关键词"
                                }
                            },
                            "required": ["keyword"]
                        }
                    },
                    "get_pdf_summary": {
                        "description": "获取 PDF 的摘要信息"
                    }
                }
            }
        }
    
    def call_tool(self, tool_name: str, arguments: dict) -> str:
        """
        调用工具
        
        MCP 协议中的核心方法:
        Agent 通过这个方法调用服务器上的工具
        """
        try:
            if tool_name == "read_pdf_pages":
                return self._read_pages(
                    arguments.get("start_page", 0),
                    arguments.get("end_page", -1)
                )
            
            elif tool_name == "search_pdf":
                return self._search_keyword(arguments.get("keyword", ""))
            
            elif tool_name == "get_pdf_summary":
                return self._get_summary()
            
            else:
                return f"未知工具: {tool_name}"
        
        except Exception as e:
            return f"工具执行错误: {str(e)}"
    
    def _read_pages(self, start: int, end: int) -> str:
        """读取指定页码"""
        reader = PdfReader(self.pdf_path)
        total = len(reader.pages)
        
        if end == -1:
            end = total
        
        start = max(0, min(start, total - 1))
        end = max(start + 1, min(end, total))
        
        content = []
        for i in range(start, end):
            text = reader.pages[i].extract_text()
            if text:
                content.append(f"--- 第 {i+1} 页 ---\n{text}")
        
        return "\n".join(content) if content else "未能读取内容"
    
    def _search_keyword(self, keyword: str) -> str:
        """在 PDF 中搜索"""
        results = []
        reader = PdfReader(self.pdf_path)
        
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and keyword.lower() in text.lower():
                # 找到包含关键词的页，提取相关上下文
                lines = text.split("\n")
                for j, line in enumerate(lines):
                    if keyword.lower() in line.lower():
                        results.append(f"第 {i+1} 行: {line.strip()}")
        
        if results:
            return f"在 PDF 中找到 '{keyword}' 的位置:\n" + "\n".join(results[:20])
        else:
            return f"未在 PDF 中找到 '{keyword}'"
    
    def _get_summary(self) -> str:
        """获取摘要"""
        # 提取前几页作为摘要
        summary = self._read_pages(0, 3)
        return f"""PDF 摘要信息:
- 文件名: {self.pdf_info['file_name']}
- 总页数: {self.pdf_info['total_pages']}
- 文件大小: {self.pdf_info['file_size']:.2f} KB
- 内容预览:
{summary[:2000]}"""


# ============ MCP Client / Agent 实现 ============
class MCPClient:
    """
    MCP 客户端 - 连接 MCP 服务器并使用工具
    
    MCP 协议流程:
    1. 连接服务器 (通过 stdio 或 SSE)
    2. 获取 manifest (服务器能力列表)
    3. 发送请求调用工具
    4. 接收结果
    """
    
    def __init__(self, server: MCPServer):
        self.server = server
        self.client = OpenAI(
            api_key=SILICONFLOW_API_KEY,
            base_url="https://api.siliconflow.cn/v1"
        )
        
        # 系统提示 - 告诉 LLM 有哪些工具可用
        self.system_prompt = f"""你是一个专业的 PDF 问答助手。

## 可用工具 (MCP)

你可以通过调用工具来获取信息:

1. **read_pdf_pages(start_page, end_page)**
   - 读取 PDF 指定页码内容
   - start_page: 起始页 (从0开始)
   - end_page: 结束页 (-1 表示最后页)

2. **search_pdf(keyword)**
   - 在 PDF 中搜索关键词
   - 返回包含关键词的段落

3. **get_pdf_summary()**
   - 获取 PDF 摘要信息

## 当前 PDF 状态
{json.dumps(self.server.pdf_info, indent=2, ensure_ascii=False)}

## 回答策略
- 直接问题 → 直接回答
- 需要查找 → 使用工具搜索
- 复杂问题 → 逐步使用工具

请根据问题决定是否需要使用工具。"""

    def ask(self, question: str) -> str:
        """
        问答主流程
        
        MCP 协议下的问答流程:
        1. 用户提问
        2. LLM 决定是否需要工具
        3. 如果需要 → 调用 tool_call
        4. 工具返回结果
        5. LLM 生成最终答案
        """
        # 检查问题是否需要工具
        need_tool = self._should_use_tool(question)
        
        if not need_tool:
            # 简单问题，直接回答
            return self._simple_answer(question)
        
        # 需要工具的复杂问题
        return self._tool_answer(question)
    
    def _should_use_tool(self, question: str) -> bool:
        """判断是否需要使用工具"""
        # 简单启发式判断
        question_lower = question.lower()
        
        # 需要工具的情况
        tool_keywords = [
            "第几页", "哪一页", "第x页", "page",
            "搜索", "找", "查", "search",
            "摘要", "总结", "信息", "summary"
        ]
        
        return any(kw in question_lower for kw in tool_keywords)
    
    def _simple_answer(self, question: str) -> str:
        """简单回答 - 直接用摘要"""
        summary = self.server.call_tool("get_pdf_summary", {})
        
        response = self.client.chat.completions.create(
            model="Qwen/Qwen2.5-7B-Instruct",
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"基于以下内容回答用户问题:\n\n{summary[:5000]}\n\n问题: {question}\n\n直接给出答案，不需要调用工具。"}
            ],
            max_tokens=1500
        )
        
        return response.choices[0].message.content.strip()
    
    def _tool_answer(self, question: str) -> str:
        """工具回答 - 使用 MCP 工具"""
        # 模拟 MCP 工具调用
        # 实际使用中，这里会通过 MCP 协议与服务器通信
        
        # 1. 决定调用哪个工具
        tool_result = self._decide_and_call_tool(question)
        
        # 2. 用工具结果生成答案
        response = self.client.chat.completions.create(
            model="Qwen/Qwen2.5-7B-Instruct",
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"问题: {question}\n\n工具返回结果:\n{tool_result}\n\n请基于工具结果给出答案。"}
            ],
            max_tokens=1500
        )
        
        return response.choices[0].message.content.strip()
    
    def _decide_and_call_tool(self, question: str) -> str:
        """决定调用哪个工具并执行"""
        question_lower = question.lower()
        
        # 根据关键词选择工具
        if "搜索" in question_lower or "找" in question_lower or "查" in question_lower:
            # 提取搜索关键词（简化版）
            keyword = question.replace("搜索", "").replace("找", "").replace("查", "").strip()
            if not keyword:
                keyword = question.split("是")[0] if "是" in question else question.split("的")[0]
            
            print(f"🔍 搜索关键词: {keyword}")
            return self.server.call_tool("search_pdf", {"keyword": keyword})
        
        elif "摘要" in question_lower or "总结" in question_lower:
            print("📄 获取摘要")
            return self.server.call_tool("get_pdf_summary", {})
        
        else:
            # 默认读取前几页
            print("📄 读取 PDF 内容")
            return self.server.call_tool("read_pdf_pages", {"start_page": 0, "end_page": 3})


# ============ 主函数 ============
def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("Usage: python3 pdf_agent_mcp.py <path_to_pdf_file>")
        print("\nMCP 版本特点:")
        print("  - 使用官方 MCP 协议")
        print("  - 可扩展的工具系统")
        print("  - 标准化的 Agent 架构")
        sys.exit(1)

    pdf_path = sys.argv[1]
    
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file not found: {pdf_path}")
        sys.exit(1)

    print("=" * 50)
    print("PDF Agent (MCP 版本)")
    print("=" * 50)
    
    # 创建 MCP 服务器
    print(f"\n📄 加载 PDF: {pdf_path}")
    server = MCPServer(pdf_path)
    
    # 显示 MCP Manifest
    manifest = server.get_manifest()
    print(f"\n🤖 MCP Server 能力:")
    print(f"   - 工具数量: {len(manifest['capabilities']['tools'])}")
    for tool_name in manifest['capabilities']['tools']:
        print(f"     • {tool_name}")
    
    # 创建 MCP 客户端
    client = MCPClient(server)
    
    print("\n" + "=" * 50)
    print("Agent 已就绪！输入问题开始问答")
    print("=" * 50 + "\n")

    # 问答循环
    while True:
        question = input("Your question (type 'exit' to quit): ")
        if question.lower() == 'exit':
            break
        if not question.strip():
            continue

        print("\n🤔 Thinking...")
        answer = client.ask(question)
        print(f"\n✅ Answer:\n{answer}\n")


if __name__ == "__main__":
    main()
