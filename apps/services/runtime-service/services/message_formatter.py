"""消息格式处理模块

职责：
- 构建 execution_steps（从累积数据构建）
- 格式化工具调用
- 合并工具调用列表
- 其他消息格式转换逻辑
"""

import json
from typing import Any, Literal, Sequence, TypedDict


class ToolCallChunk(TypedDict, total=False):
    """工具调用数据结构"""
    id: str
    name: str
    args: object
    result: str
    status: Literal["calling", "completed", "error"]


class ExecutionStep(TypedDict, total=False):
    """执行步骤数据结构"""
    type: Literal["thinking", "tool_call", "tool_result"]
    timestamp: int
    content: str  # 思考过程内容（type === 'thinking'）
    tool_call: ToolCallChunk  # 工具调用信息（type === 'tool_call' | 'tool_result')


def sanitize_for_json(value: object) -> object:
    """Best-effort sanitize arbitrary python objects into JSON-serializable types."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): sanitize_for_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [sanitize_for_json(v) for v in value]
    return str(value)


def try_parse_json_str(value: object) -> object:
    """尝试将字符串解析为 JSON"""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if not text:
        return value
    # Heuristic: only attempt JSON parse when it looks like JSON.
    if not (text.startswith("{") or text.startswith("[")):
        return value
    try:
        return json.loads(text)
    except Exception:
        return value


def extract_tool_calls_from_message_obj(msg: object) -> list[ToolCallChunk]:
    """Extract tool call requests from an AIMessage/AIMessageChunk-like object."""
    extracted: list[ToolCallChunk] = []

    # 1) Newer langchain messages: msg.tool_calls
    tool_calls = getattr(msg, "tool_calls", None)
    if tool_calls:
        for tc in tool_calls:
            if isinstance(tc, dict):
                name = str(tc.get("name", "") or "")
                args_obj = try_parse_json_str(tc.get("args", tc.get("arguments")))
                extracted.append(
                    {
                        "id": str(tc.get("id", tc.get("tool_call_id", "")) or ""),
                        "name": name,
                        "args": sanitize_for_json(args_obj),
                        "status": "calling",
                    }
                )
            else:
                # ToolCall-like object
                name = str(getattr(tc, "name", "") or "")
                args_obj = try_parse_json_str(getattr(tc, "args", None))
                extracted.append(
                    {
                        "id": str(getattr(tc, "id", "") or ""),
                        "name": name,
                        "args": sanitize_for_json(args_obj),
                        "status": "calling",
                    }
                )

    # 2) OpenAI-style: msg.additional_kwargs["tool_calls"]
    additional_kwargs = getattr(msg, "additional_kwargs", None)
    if isinstance(additional_kwargs, dict):
        ak_tool_calls = additional_kwargs.get("tool_calls")
        if isinstance(ak_tool_calls, list):
            for tc in ak_tool_calls:
                if not isinstance(tc, dict):
                    continue
                func = tc.get("function") if isinstance(tc.get("function"), dict) else {}
                name = str(tc.get("name") or func.get("name") or "")
                args_obj = (
                    tc.get("args")
                    or tc.get("arguments")
                    or func.get("arguments")
                    or func.get("args")
                )
                args_obj = try_parse_json_str(args_obj)
                extracted.append(
                    {
                        "id": str(tc.get("id", tc.get("tool_call_id", "")) or ""),
                        "name": name,
                        "args": sanitize_for_json(args_obj),
                        "status": "calling",
                    }
                )

    return extracted


def extract_tool_steps_from_intermediate_steps(value: object) -> list[ToolCallChunk]:
    """Extract completed tool calls from agent-like intermediate_steps."""
    if not isinstance(value, list):
        return []

    completed: list[ToolCallChunk] = []
    for step in value:
        # Common patterns:
        # - (AgentAction, tool_result)
        # - {"tool": "...", "tool_input": ..., "output": ...}
        if isinstance(step, (tuple, list)) and len(step) >= 2:
            action = step[0]
            result = step[1]
            name = str(
                getattr(action, "tool", None)
                or getattr(action, "tool_name", None)
                or getattr(action, "name", None)
                or ""
            )
            args_obj = getattr(action, "tool_input", None) or getattr(action, "args", None)
            completed.append(
                {
                    "id": str(getattr(action, "tool_call_id", "") or ""),
                    "name": name,
                    "args": sanitize_for_json(try_parse_json_str(args_obj)),
                    "result": str(result) if result is not None else "",
                    "status": "completed",
                }
            )
        elif isinstance(step, dict):
            name = str(step.get("tool") or step.get("name") or "")
            args_obj = step.get("tool_input") or step.get("args") or step.get("input")
            result = step.get("output") or step.get("result")
            completed.append(
                {
                    "id": str(step.get("id") or step.get("tool_call_id") or ""),
                    "name": name,
                    "args": sanitize_for_json(try_parse_json_str(args_obj)),
                    "result": str(result) if result is not None else "",
                    "status": "completed",
                }
            )

    return completed


def extract_content_from_event(event: Any) -> str:
    """从事件中提取文本内容"""
    # 如果是消息对象（如 AIMessageChunk），直接提取内容
    if hasattr(event, "content"):
        content = event.content
        # content 可能是字符串、列表或其他类型
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            # 如果是列表，提取所有文本内容
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and "text" in item:
                    text_parts.append(item["text"])
            return "".join(text_parts) if text_parts else ""
        elif content:
            return str(content)
    
    # 如果是字典格式
    if isinstance(event, dict):
        if "messages" in event:
            # 提取最后一条消息的内容
            for msg in reversed(event["messages"]):
                if hasattr(msg, "content") and msg.content:
                    content = msg.content
                    if isinstance(content, str):
                        return content
                    elif isinstance(content, list):
                        text_parts = [str(item) for item in content if item]
                        return "".join(text_parts) if text_parts else ""
                    return str(content)
        elif "content" in event:
            return str(event["content"])
    
    # 最后尝试转换为字符串
    return str(event)


def extract_thinking_from_message(msg: Any) -> str:
    """从 AIMessage 中提取思考过程
    
    从以下位置提取思考过程：
    1. content 列表中的 type: "thinking" 项
    2. response_metadata 中的思考过程字段
    3. additional_kwargs 中的思考过程字段
    
    Args:
        msg: AIMessage 对象
        
    Returns:
        合并后的思考过程字符串
    """
    thinking_parts: list[str] = []
    
    # 1. 从 content 列表中提取思考过程
    if hasattr(msg, "content") and msg.content:
        content = msg.content
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    item_type = item.get("type", "")
                    # 提取 type: "thinking" 的项
                    if item_type == "thinking" and "thinking" in item:
                        thinking_text = item["thinking"]
                        if isinstance(thinking_text, str) and thinking_text:
                            thinking_parts.append(thinking_text)
    
    # 2. 从 response_metadata 中提取思考过程
    if hasattr(msg, "response_metadata") and msg.response_metadata:
        metadata_dict = msg.response_metadata
        if isinstance(metadata_dict, dict):
            # 检查常见的思考过程字段
            thought_text = (
                metadata_dict.get("thinking") or
                metadata_dict.get("reasoning") or
                metadata_dict.get("thought_chain") or
                metadata_dict.get("extended_thinking")
            )
            if thought_text:
                thought_str = str(thought_text)
                if thought_str:
                    thinking_parts.append(thought_str)
    
    # 3. 从 additional_kwargs 中提取思考过程
    if hasattr(msg, "additional_kwargs") and msg.additional_kwargs:
        additional = msg.additional_kwargs
        if isinstance(additional, dict):
            thought_text = (
                additional.get("thinking") or
                additional.get("reasoning") or
                additional.get("thought_chain")
            )
            if thought_text:
                thought_str = str(thought_text)
                if thought_str:
                    thinking_parts.append(thought_str)
    
    # 合并所有思考过程，用换行符分隔
    return "\n".join(thinking_parts) if thinking_parts else ""


def merge_tool_calls(
    existing: list[ToolCallChunk], 
    incoming: list[ToolCallChunk]
) -> list[ToolCallChunk]:
    """合并工具调用列表，使用 id 作为主键
    
    Args:
        existing: 已有的工具调用列表
        incoming: 新增的工具调用列表
        
    Returns:
        合并后的工具调用列表
    """
    tool_call_map: dict[str, ToolCallChunk] = {}
    
    # 先添加已有的
    for tc in existing:
        tc_id = tc.get("id", "")
        if tc_id:
            tool_call_map[tc_id] = tc
    
    # 再添加/更新新的
    for tc in incoming:
        tc_id = tc.get("id", "")
        if tc_id:
            if tc_id in tool_call_map:
                # 合并：保留已有字段，更新新字段
                merged = {**tool_call_map[tc_id], **tc}
                tool_call_map[tc_id] = merged  # type: ignore
            else:
                tool_call_map[tc_id] = tc
    
    return list(tool_call_map.values())


def build_execution_steps(
    thought_chain: str | Sequence[str],
    tool_calls: list[ToolCallChunk],
) -> list[ExecutionStep]:
    """从累积数据构建 execution_steps
    
    Args:
        thought_chain: 累积的思考过程
        tool_calls: 累积的工具调用列表（包含 calling 和 completed 状态）
        
    Returns:
        按时间顺序排列的执行步骤列表
    """
    steps: list[ExecutionStep] = []
    timestamp = 1
    
    # 1. 添加思考过程（如果有）
    if isinstance(thought_chain, str):
        if thought_chain:
            steps.append({
                "type": "thinking",
                "timestamp": timestamp,
                "content": thought_chain,
            })
            timestamp += 1
    else:
        for seg in thought_chain:
            if isinstance(seg, str) and seg:
                steps.append({
                    "type": "thinking",
                    "timestamp": timestamp,
                    "content": seg,
                })
                timestamp += 1
    
    # 2. 添加工具调用（区分 calling 和 completed/error）
    # 按 id 分组，先 calling 后 result
    tool_call_ids_seen: set[str] = set()
    
    for tc in tool_calls:
        tc_id = tc.get("id", "")
        tc_status = tc.get("status", "calling")
        
        if tc_status == "calling":
            # 工具调用请求
            steps.append({
                "type": "tool_call",
                "timestamp": timestamp,
                "tool_call": tc,
            })
            timestamp += 1
            tool_call_ids_seen.add(tc_id)
        elif tc_status in ("completed", "error"):
            # 工具调用结果
            steps.append({
                "type": "tool_result",
                "timestamp": timestamp,
                "tool_call": tc,
            })
            timestamp += 1
    
    return steps


def format_assistant_content(
    text: str,
    execution_steps: list[ExecutionStep],
) -> dict[str, Any]:
    """格式化 AI 回复内容
    
    Args:
        text: 最终回答文本
        execution_steps: 执行步骤列表
        
    Returns:
        格式化后的内容字典
    """
    return {
        "text": text,
        "execution_steps": execution_steps,
    }

