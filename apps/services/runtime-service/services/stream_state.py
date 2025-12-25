"""流状态管理模块

职责：管理流式响应过程中的所有状态，包括：
- chunk_id 计数
- 工具调用追踪 (tool_call_name_by_id, tool_call_args_by_id)
- 消息边界检测 (ai_message_seq, current_ai_message_id)
- 累积数据 (accumulated_text, accumulated_tool_calls)
- 执行步骤时间线 (execution_steps_timeline)
"""

from dataclasses import dataclass, field
from typing import Any

from services.message_formatter import ExecutionStep, ToolCallChunk


@dataclass
class StreamState:
    """流式响应状态管理
    
    封装流式聊天过程中需要追踪的所有状态，便于在各处理模块间传递和更新。
    """
    
    # 基础计数器
    chunk_id: int = 0
    has_yielded: bool = False
    tool_call_seq: int = 0
    ai_message_seq: int = 0
    
    # 当前消息边界
    current_ai_message_id: str | None = None
    last_boundary_id: str | None = None
    
    # 工具调用追踪
    tool_call_name_by_id: dict[str, str] = field(default_factory=dict)
    tool_call_args_by_id: dict[str, Any] = field(default_factory=dict)
    
    # 累积数据
    accumulated_text: str = ""
    accumulated_thought_chain: str = ""
    accumulated_tool_calls: list[ToolCallChunk] = field(default_factory=list)
    
    # 执行步骤时间线
    execution_steps_timeline: list[ExecutionStep] = field(default_factory=list)
    thinking_step_by_ai_message_id: dict[str, ExecutionStep] = field(default_factory=dict)
    tool_call_step_by_id: dict[str, ExecutionStep] = field(default_factory=dict)
    tool_result_step_by_id: dict[str, ExecutionStep] = field(default_factory=dict)
    
    def next_chunk_id(self) -> int:
        """获取下一个 chunk_id"""
        self.chunk_id += 1
        return self.chunk_id
    
    def next_tool_call_id(self) -> str:
        """生成下一个工具调用 ID"""
        self.tool_call_seq += 1
        return f"toolcall-{self.tool_call_seq}"
    
    def set_message_boundary(self, boundary_id: str) -> None:
        """设置新的消息边界"""
        self.current_ai_message_id = boundary_id
        self.last_boundary_id = boundary_id
    
    def new_ai_message_boundary(self) -> str:
        """创建新的 AIMessage 边界"""
        self.ai_message_seq += 1
        boundary_id = f"ai_msg_{self.ai_message_seq}"
        self.set_message_boundary(boundary_id)
        return boundary_id
    
    def register_tool_call(self, tc_id: str, name: str | None = None, args: Any = None) -> None:
        """注册工具调用信息"""
        if name:
            self.tool_call_name_by_id[tc_id] = name
        if args is not None:
            self.tool_call_args_by_id[tc_id] = args
    
    def get_tool_name(self, tc_id: str) -> str:
        """根据 ID 获取工具名称"""
        return self.tool_call_name_by_id.get(tc_id, "")
    
    def get_tool_args(self, tc_id: str) -> Any:
        """根据 ID 获取工具参数"""
        return self.tool_call_args_by_id.get(tc_id)
    
    def accumulate_text(self, text: str) -> None:
        """累积文本内容"""
        self.accumulated_text += text
    
    def accumulate_thought(self, thought: str) -> None:
        """累积思考过程"""
        self.accumulated_thought_chain += thought
    
    def mark_yielded(self) -> None:
        """标记已经 yield 过数据"""
        self.has_yielded = True
    
    def add_thinking_step(self, thinking_text: str) -> None:
        """添加思考步骤到时间线
        
        按 ai_message_id 聚合思考内容
        """
        ai_id = self.current_ai_message_id or "unknown"
        thinking_step = self.thinking_step_by_ai_message_id.get(ai_id)
        
        if thinking_step is None:
            thinking_step = {
                "type": "thinking",
                "timestamp": self.chunk_id,
                "content": "",
            }
            self.thinking_step_by_ai_message_id[ai_id] = thinking_step
            self.execution_steps_timeline.append(thinking_step)
        
        thinking_step["content"] = (thinking_step.get("content") or "") + thinking_text
    
    def add_tool_call_step(self, tool_call: ToolCallChunk) -> None:
        """添加工具调用步骤到时间线"""
        tc_id = str(tool_call.get("id") or "")
        if not tc_id:
            return
        
        existing = self.tool_call_step_by_id.get(tc_id)
        if existing is None:
            step: ExecutionStep = {
                "type": "tool_call",
                "timestamp": self.chunk_id,
                "tool_call": tool_call,
            }
            self.tool_call_step_by_id[tc_id] = step
            self.execution_steps_timeline.append(step)
        else:
            # 更新已有步骤
            prev_tc = existing.get("tool_call") or {}
            existing["tool_call"] = {**prev_tc, **tool_call}  # type: ignore
    
    def add_tool_result_step(self, tool_call: ToolCallChunk) -> None:
        """添加工具结果步骤到时间线
        
        如果已存在同 id 的 tool_call step，则更新该 step
        """
        tc_id = str(tool_call.get("id") or "")
        if not tc_id:
            return
        
        existing_call_step = self.tool_call_step_by_id.get(tc_id)
        if existing_call_step is not None:
            # 更新已有的 tool_call step 为 tool_result
            prev_tc = existing_call_step.get("tool_call") or {}
            existing_call_step["type"] = "tool_result"
            existing_call_step["tool_call"] = {**prev_tc, **tool_call}  # type: ignore
            self.tool_result_step_by_id[tc_id] = existing_call_step
        elif tc_id not in self.tool_result_step_by_id:
            # 创建新的 tool_result step
            step: ExecutionStep = {
                "type": "tool_result",
                "timestamp": self.chunk_id,
                "tool_call": tool_call,
            }
            self.tool_result_step_by_id[tc_id] = step
            self.execution_steps_timeline.append(step)
    
    def get_ordered_execution_steps(self) -> list[ExecutionStep]:
        """获取按时间排序的执行步骤列表"""
        ordered = sorted(
            self.execution_steps_timeline,
            key=lambda s: int(s.get("timestamp") or 0)
        )
        
        # 规范化步骤
        execution_steps: list[ExecutionStep] = []
        for i, step in enumerate(ordered, start=1):
            normalized: ExecutionStep = {}
            if "type" in step:
                normalized["type"] = step["type"]  # type: ignore
            normalized["timestamp"] = i
            if "content" in step and step.get("content"):
                normalized["content"] = str(step.get("content") or "")
            if "tool_call" in step and step.get("tool_call"):
                normalized["tool_call"] = step.get("tool_call")  # type: ignore
            execution_steps.append(normalized)
        
        return execution_steps

