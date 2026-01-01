export interface ChatInput {
  message: string;
  thread_id: string;
  userAction?: string;
  mode?: 'debug' | 'published';
  /**
   * 用于断线续传：传入已存在的 run_id 后将跳过创建 run，直接续传 events。
   */
  run_id?: number;
  /**
   * 用于断线续传：从该事件 ID 之后开始续传（默认 0）。
   */
  after_id?: number;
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
  _ai_message_id?: string;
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
