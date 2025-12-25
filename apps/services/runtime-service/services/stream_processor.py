"""流事件处理模块

职责：解析 LangGraph astream 事件，输出标准化数据
- 处理 stream_mode="messages" 事件
- 处理 stream_mode="updates" 事件
- 提取文本内容、思考过程、工具调用
- 生成标准化的 chunk 输出
"""

import logging
from typing import Any, AsyncGenerator

from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage

from services.message_formatter import (
    ToolCallChunk,
    extract_content_from_event,
    extract_tool_calls_from_message_obj,
    extract_tool_steps_from_intermediate_steps,
    merge_tool_calls,
    sanitize_for_json,
    try_parse_json_str,
)
from services.stream_state import StreamState

logger = logging.getLogger(__name__)


class StreamEventProcessor:
    """LangGraph 流事件处理器
    
    负责解析 astream 产生的事件，提取结构化数据并更新状态。
    """
    
    async def process_event(
        self,
        stream_mode: str,
        stream_data: Any,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理单个流事件
        
        Args:
            stream_mode: 流模式 ("messages" 或 "updates")
            stream_data: 流数据
            state: 流状态对象
            
        Yields:
            标准化的 chunk 数据
        """
        if stream_mode == "messages":
            async for chunk in self._process_messages_event(stream_data, state):
                yield chunk
        elif stream_mode == "updates":
            async for chunk in self._process_updates_event(stream_data, state):
                yield chunk
    
    async def _process_messages_event(
        self,
        stream_data: Any,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理 messages 模式的事件"""
        # stream_mode="messages" 返回的是 (message, metadata) 元组
        if isinstance(stream_data, tuple):
            msg = stream_data[0]
            msg_metadata = stream_data[1] if len(stream_data) > 1 else None
        else:
            msg = stream_data
            msg_metadata = None
        
        # 处理 AI 消息
        if isinstance(msg, (AIMessageChunk, AIMessage)):
            async for chunk in self._process_ai_message(msg, msg_metadata, state):
                yield chunk
        
        # 处理 ToolMessage
        elif isinstance(msg, ToolMessage):
            async for chunk in self._process_tool_message(msg, state):
                yield chunk
    
    async def _process_ai_message(
        self,
        msg: AIMessage | AIMessageChunk,
        msg_metadata: dict[str, Any] | None,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理 AI 消息"""
        # 检查 LangGraph metadata 以识别循环/轮次边界
        if isinstance(msg_metadata, dict):
            lg_step = msg_metadata.get("langgraph_step")
            if lg_step is not None:
                step_id = f"lg_step_{lg_step}"
                if step_id != state.current_ai_message_id:
                    state.set_message_boundary(step_id)
                    chunk_id = state.next_chunk_id()
                    state.mark_yielded()
                    yield {
                        "id": chunk_id,
                        "message_boundary": True,
                        "ai_message_id": state.current_ai_message_id,
                    }
        
        # 检测新的完整 AIMessage（非 chunk），表示新一轮思考开始
        if isinstance(msg, AIMessage) and not isinstance(msg, AIMessageChunk):
            boundary_id = state.new_ai_message_boundary()
            chunk_id = state.next_chunk_id()
            state.mark_yielded()
            yield {
                "id": chunk_id,
                "message_boundary": True,
                "ai_message_id": boundary_id,
            }
            logger.debug(f"New AIMessage boundary detected: {boundary_id}")
        
        # 处理 tool calls
        async for chunk in self._process_tool_calls_from_message(msg, state):
            yield chunk
        
        # 处理 content
        async for chunk in self._process_message_content(msg, state):
            yield chunk
        
        # 处理 response_metadata 中的思考过程
        async for chunk in self._process_response_metadata_thinking(msg, state):
            yield chunk
        
        # 处理 additional_kwargs 中的思考过程
        async for chunk in self._process_additional_kwargs_thinking(msg, state):
            yield chunk
    
    async def _process_tool_calls_from_message(
        self,
        msg: AIMessage | AIMessageChunk,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """从消息中提取工具调用"""
        tool_calls = extract_tool_calls_from_message_obj(msg)
        if not tool_calls:
            return
        
        filtered_tool_calls: list[ToolCallChunk] = []
        for tc in tool_calls:
            tc_id = tc.get("id") or ""
            tc_name = str(tc.get("name") or "")
            tc_args = tc.get("args", None)
            
            # 过滤不完整的流式片段
            if not tc_id and not tc_name:
                continue
            
            # 尝试从已知映射中回填名称
            if tc_id and not tc_name:
                backfilled = state.get_tool_name(tc_id)
                if backfilled:
                    tc["name"] = backfilled
                    tc_name = backfilled
            
            # 没有名称和参数的不输出
            if not tc_name and (tc_args is None or tc_args == {} or tc_args == []):
                continue
            
            # 生成 ID（如果没有）
            if not tc_id:
                tc_id = state.next_tool_call_id()
                tc["id"] = tc_id
            
            # 注册工具调用信息
            state.register_tool_call(tc_id, tc.get("name"), tc.get("args"))
            filtered_tool_calls.append(tc)
        
        if filtered_tool_calls:
            chunk_id = state.next_chunk_id()
            state.mark_yielded()
            yield {"id": chunk_id, "tool_calls": filtered_tool_calls}
            
            # 累积工具调用
            state.accumulated_tool_calls = merge_tool_calls(
                state.accumulated_tool_calls, filtered_tool_calls
            )
            
            # 记录时间线
            for tc in filtered_tool_calls:
                state.add_tool_call_step(tc)
    
    async def _process_message_content(
        self,
        msg: AIMessage | AIMessageChunk,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理消息内容"""
        content = msg.content
        
        if isinstance(content, str) and content:
            async for chunk in self._stream_text_content(content, state):
                yield chunk
            state.accumulate_text(content)
        
        elif isinstance(content, list):
            for item in content:
                if isinstance(item, str) and item:
                    async for chunk in self._stream_text_content(item, state):
                        yield chunk
                    state.accumulate_text(item)
                
                elif isinstance(item, dict):
                    item_type = item.get("type", "")
                    
                    # 处理思考过程 (type: thinking)
                    if item_type == "thinking" and "thinking" in item:
                        thinking_text = item["thinking"]
                        if isinstance(thinking_text, str) and thinking_text:
                            async for chunk in self._stream_thinking_content(
                                thinking_text, state
                            ):
                                yield chunk
                    
                    # 处理文本内容 (type: text 或没有 type 但有 text)
                    elif "text" in item:
                        text = item["text"]
                        if isinstance(text, str) and text:
                            async for chunk in self._stream_text_content(text, state):
                                yield chunk
                            state.accumulate_text(text)
    
    async def _process_response_metadata_thinking(
        self,
        msg: AIMessage | AIMessageChunk,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """从 response_metadata 中提取思考过程"""
        if not hasattr(msg, "response_metadata") or not msg.response_metadata:
            return
        
        metadata_dict = msg.response_metadata
        if not isinstance(metadata_dict, dict):
            return
        
        thought_text = (
            metadata_dict.get("thinking") or
            metadata_dict.get("reasoning") or
            metadata_dict.get("thought_chain") or
            metadata_dict.get("extended_thinking")
        )
        
        if thought_text:
            thought_str = str(thought_text)
            if thought_str:
                async for chunk in self._stream_thinking_content(thought_str, state):
                    yield chunk
    
    async def _process_additional_kwargs_thinking(
        self,
        msg: AIMessage | AIMessageChunk,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """从 additional_kwargs 中提取思考过程"""
        if not hasattr(msg, "additional_kwargs") or not msg.additional_kwargs:
            return
        
        additional = msg.additional_kwargs
        if not isinstance(additional, dict):
            return
        
        thought_text = (
            additional.get("thinking") or
            additional.get("reasoning") or
            additional.get("thought_chain")
        )
        
        if thought_text:
            thought_str = str(thought_text)
            if thought_str:
                async for chunk in self._stream_thinking_content(thought_str, state):
                    yield chunk
    
    async def _process_tool_message(
        self,
        msg: ToolMessage,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理 ToolMessage（工具执行结果）"""
        tool_call_id = str(getattr(msg, "tool_call_id", "") or "")
        tool_name = str(getattr(msg, "name", "") or "")
        
        if tool_call_id:
            tool_name = tool_name or state.get_tool_name(tool_call_id)
        
        args_obj = state.get_tool_args(tool_call_id) if tool_call_id else None
        result_text = extract_content_from_event(msg)
        
        completed_tool_call: ToolCallChunk = {
            "id": tool_call_id,
            "name": tool_name,
            "args": sanitize_for_json(args_obj) if args_obj is not None else {},
            "result": result_text,
            "status": "completed",
        }
        
        chunk_id = state.next_chunk_id()
        state.mark_yielded()
        yield {"id": chunk_id, "tool_calls": [completed_tool_call]}
        
        # 累积工具调用结果
        state.accumulated_tool_calls = merge_tool_calls(
            state.accumulated_tool_calls, [completed_tool_call]
        )
        
        # 记录时间线
        state.add_tool_result_step(completed_tool_call)
    
    async def _process_updates_event(
        self,
        stream_data: Any,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理 updates 模式的事件"""
        if not isinstance(stream_data, dict):
            return
        
        for node_name, node_data in stream_data.items():
            if not isinstance(node_data, dict):
                continue
            
            # 1) 解析工具调用/工具结果 (intermediate_steps)
            async for chunk in self._process_intermediate_steps(node_data, state):
                yield chunk
            
            # 2) 节点直接输出的 tool_calls（请求阶段）
            async for chunk in self._process_node_tool_calls(node_data, state):
                yield chunk
            
            # 3) 节点数据中的思考过程
            async for chunk in self._process_node_thinking(node_data, state):
                yield chunk
    
    async def _process_intermediate_steps(
        self,
        node_data: dict[str, Any],
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理 intermediate_steps"""
        intermediate_steps = node_data.get("intermediate_steps")
        tool_steps = extract_tool_steps_from_intermediate_steps(intermediate_steps)
        
        if not tool_steps:
            return
        
        for tc in tool_steps:
            tc_id = tc.get("id") or ""
            if not tc_id:
                tc_id = state.next_tool_call_id()
                tc["id"] = tc_id
            state.register_tool_call(tc_id, tc.get("name"), tc.get("args"))
        
        chunk_id = state.next_chunk_id()
        state.mark_yielded()
        yield {"id": chunk_id, "tool_calls": tool_steps}
        
        # 累积工具调用
        state.accumulated_tool_calls = merge_tool_calls(
            state.accumulated_tool_calls, tool_steps
        )
        
        # 记录时间线
        for tc in tool_steps:
            state.add_tool_result_step(tc)
    
    async def _process_node_tool_calls(
        self,
        node_data: dict[str, Any],
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理节点直接输出的 tool_calls"""
        node_tool_calls = node_data.get("tool_calls")
        if not isinstance(node_tool_calls, list) or not node_tool_calls:
            return
        
        extracted_calls: list[ToolCallChunk] = []
        for tc in node_tool_calls:
            if not isinstance(tc, dict):
                continue
            
            tc_id = str(tc.get("id") or tc.get("tool_call_id") or state.next_tool_call_id())
            name = str(tc.get("name") or tc.get("tool") or "")
            args_obj = try_parse_json_str(
                tc.get("args") or tc.get("tool_input") or tc.get("arguments")
            )
            
            if not name and (args_obj is None or args_obj == {} or args_obj == []):
                continue
            
            extracted_calls.append({
                "id": tc_id,
                "name": name,
                "args": sanitize_for_json(args_obj),
                "status": "calling",
            })
            state.register_tool_call(tc_id, name, sanitize_for_json(args_obj))
        
        if extracted_calls:
            chunk_id = state.next_chunk_id()
            state.mark_yielded()
            yield {"id": chunk_id, "tool_calls": extracted_calls}
            
            # 累积工具调用
            state.accumulated_tool_calls = merge_tool_calls(
                state.accumulated_tool_calls, extracted_calls
            )
            
            # 记录时间线
            for tc in extracted_calls:
                state.add_tool_call_step(tc)
    
    async def _process_node_thinking(
        self,
        node_data: dict[str, Any],
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """处理节点数据中的思考过程"""
        thought_text = None
        for key in ["thinking", "reasoning", "thought_chain", "intermediate_steps"]:
            if key in node_data:
                value = node_data[key]
                if value:
                    thought_text = str(value)
                    break
        
        if thought_text:
            async for chunk in self._stream_thinking_content(thought_text, state):
                yield chunk
    
    async def _stream_text_content(
        self,
        content: str,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """流式输出文本内容"""
        for char in content:
            chunk_id = state.next_chunk_id()
            state.mark_yielded()
            result: dict[str, Any] = {"id": chunk_id, "text": char}
            if state.current_ai_message_id:
                result["ai_message_id"] = state.current_ai_message_id
            yield result
    
    async def _stream_thinking_content(
        self,
        thinking_text: str,
        state: StreamState,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """流式输出思考过程"""
        for char in thinking_text:
            chunk_id = state.next_chunk_id()
            state.mark_yielded()
            result: dict[str, Any] = {"id": chunk_id, "thought_chain": char}
            if state.current_ai_message_id:
                result["ai_message_id"] = state.current_ai_message_id
            yield result
        
        # 累积思考过程
        state.accumulate_thought(thinking_text)
        state.add_thinking_step(thinking_text)

