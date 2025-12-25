export interface ChatInput {
  message: string;
  thread_id: string;
  userAction?: string;
  mode?: 'debug' | 'published';
}

export type ToolCallStatus = 'calling' | 'completed' | 'error';

export interface ToolCall {
  id: string;
  name: string;
  args?: unknown;
  result?: string;
  status: ToolCallStatus;
}

// 执行步骤类型
export type ExecutionStepType = 'thinking' | 'tool_call' | 'tool_result';

export interface ExecutionStep {
  type: ExecutionStepType;
  timestamp: number;
  content?: string;  // 思考过程内容（type === 'thinking'）
  tool_call?: ToolCall;  // 工具调用信息（type === 'tool_call' | 'tool_result')
}

export interface ChatOutput {
  id?: number;
  text?: string;
  thought_chain?: string;
  tool_calls?: ToolCall[];
  execution_steps?: ExecutionStep[];
  message_boundary?: boolean;
  ai_message_id?: string;
}

export interface ChatMessage {
  content: { 
    text: string; 
    execution_steps?: ExecutionStep[];
  };
  role: string;
}

