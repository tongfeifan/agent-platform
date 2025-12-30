import {
  AbstractChatProvider,
  AbstractXRequestClass,
} from '@ant-design/x-sdk';
import type { TransformMessage, XRequestOptions } from '@ant-design/x-sdk';
import type { 
  ChatInput, 
  ChatOutput, 
  ChatMessage, 
  ExecutionStep, 
  ToolCall, 
  ExecutionStepType 
} from './types';
import { tokenStorage } from '../../utils/storage';

export class AgentChatRequest extends AbstractXRequestClass<ChatInput, ChatOutput> {
  agentId: number;
  token: string | null;
  mode: 'debug' | 'published';
  abortController: AbortController | null = null;
  _isRequesting = false;

  constructor(agentId: number, token: string | null, mode: 'debug' | 'published', baseURL: string, options: XRequestOptions<ChatInput, ChatOutput>) {
    super(baseURL, options);
    this.agentId = agentId;
    this.token = token;
    this.mode = mode;
  }

  get isRequesting(): boolean {
    return this._isRequesting;
  }

  get manual(): boolean {
    return true;
  }

  get asyncHandler(): Promise<any> {
    return Promise.resolve();
  }

  get isTimeout(): boolean {
    return false;
  }

  get isStreamTimeout(): boolean {
    return false;
  }

  run(params?: ChatInput | undefined): void {
    if (!params) return;

    const runRequest = async (): Promise<void> => {
      this._isRequesting = true;
      this.abortController = new AbortController();
      const { callbacks } = this.options;

      // 使用相对路径，通过 Vite 代理转发到 runtime 服务
      const url = `/api/runtime/agents/${this.agentId}/chat`;

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      };
      if (this.token) {
        headers['Authorization'] = `Bearer ${this.token}`;
      }

      try {
        const response = await fetch(url, {
          method: 'POST',
          headers,
          body: JSON.stringify({
            message: params.message,
            thread_id: params.thread_id,
            mode: params.mode || this.mode || 'published',
          }),
          signal: this.abortController.signal,
        });

        if (response.status === 401) {
          tokenStorage.remove();
          const currentPath = window.location.pathname;
          if (currentPath !== '/login') {
            window.location.href = '/login';
          }
          throw new Error('Not authenticated');
        }

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        if (!response.body) {
          throw new Error('Response body is null');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let accumulatedText = '';
        let accumulatedThoughtChain = '';
        const accumulatedToolCalls: ToolCall[] = [];
        let lastAiMessageId: string | undefined;

        while (true) {
          const { done, value } = await reader.read();

          if (done) {
            this._isRequesting = false;
            callbacks?.onSuccess(
              [
                {
                  text: accumulatedText,
                  thought_chain: accumulatedThoughtChain,
                  tool_calls: accumulatedToolCalls,
                },
              ],
              new Headers()
            );
            break;
          }

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (!line.startsWith('data: ')) continue;
            const data = line.slice(6).trim();
            if (!data) continue;

            try {
              const parsed = JSON.parse(data) as Partial<ChatOutput> & {
                tool_calls?: ToolCall[];
              };

              // 检测消息边界 - 新的 AI 消息开始
              if (parsed.message_boundary) {
                // 发送边界标记告知 provider
                callbacks?.onUpdate?.({
                  text: '',
                  thought_chain: '',
                  message_boundary: true,
                  ai_message_id: parsed.ai_message_id
                }, new Headers());
              }

              if (parsed.ai_message_id && parsed.ai_message_id !== lastAiMessageId) {
                lastAiMessageId = parsed.ai_message_id;
              }

              if (parsed.text) {
                accumulatedText += parsed.text;
                callbacks?.onUpdate?.({ text: parsed.text, ai_message_id: parsed.ai_message_id }, new Headers());
              }

              if (parsed.thought_chain) {
                accumulatedThoughtChain += parsed.thought_chain;
                // 关键：必须把 thought_chain 也通过 onUpdate 往下游派发，
                // 否则 transformMessage/contentRender 拿不到 ext_text，自然也不会展示思考过程
                callbacks?.onUpdate?.({ text: '', thought_chain: parsed.thought_chain, ai_message_id: parsed.ai_message_id }, new Headers());
              }

              if (parsed.tool_calls && Array.isArray(parsed.tool_calls) && parsed.tool_calls.length > 0) {
                accumulatedToolCalls.push(...parsed.tool_calls);
                callbacks?.onUpdate?.({ text: '', tool_calls: parsed.tool_calls, ai_message_id: parsed.ai_message_id }, new Headers());
              }

              if ((parsed as any).execution_steps && Array.isArray((parsed as any).execution_steps)) {
                callbacks?.onUpdate?.(
                  { text: '', execution_steps: (parsed as any).execution_steps } as any,
                  new Headers()
                );
              }
            } catch {
              // 如果不是JSON，可能是纯文本
              accumulatedText += data;
              callbacks?.onUpdate?.({ text: data }, new Headers());
            }
          }
        }
      } catch (error) {
        this._isRequesting = false;
        this.options.callbacks?.onError?.(error as Error);
      }
    };

    void runRequest();
  }

  abort(): void {
    if (this.abortController) {
      this.abortController.abort();
      this.abortController = null;
    }
  }
}

export class AgentChatProvider extends AbstractChatProvider<ChatMessage, ChatInput, ChatOutput> {
  agentId: number;
  token: string | null;
  threadId: string;
  mode: 'debug' | 'published';

  constructor(agentId: number, token: string | null, mode: 'debug' | 'published', threadId: string, baseURL: string) {
    super({
      request: new AgentChatRequest(agentId, token, mode, baseURL, {}),
    });
    this.agentId = agentId;
    this.token = token;
    this.mode = mode;
    this.threadId = threadId;
  }

  transformParams(requestParams: Partial<ChatInput>, options: XRequestOptions<ChatInput, ChatOutput>): ChatInput {
    if (typeof requestParams !== 'object') {
      throw new Error('requestParams must be an object');
    }

    if (requestParams.userAction === 'retry') {
      const messages = this.getMessages();
      const queryMessage = (messages || [])?.reverse().find(({ role }) => {
        return role === 'user';
      });

      return {
        message: queryMessage?.content?.text || '',
        thread_id: this.threadId,
        mode: requestParams.mode || this.mode,
        ...(options?.params || {}),
        ...(requestParams || {}),
      } as ChatInput;
    }

    return {
      message: requestParams.message || '',
      thread_id: this.threadId,
      mode: requestParams.mode || this.mode,
      ...(options?.params || {}),
      ...(requestParams || {}),
    } as ChatInput;
  }

  transformLocalMessage(requestParams: Partial<ChatInput>): ChatMessage {
    return {
      content: { text: requestParams.message || '' },
      role: 'user',
    };
  }

  transformMessage(info: TransformMessage<ChatMessage, ChatOutput>): ChatMessage {
    const { originMessage, chunk } = info || {};

    if (!chunk) {
      return {
        content: originMessage?.content || { text: '', execution_steps: [] },
        role: 'assistant',
      };
    }

    const content = originMessage?.content || { 
      text: '', 
      execution_steps: [] as ExecutionStep[],
    };

    // 累积 text
    let newText = content.text || '';
    if (chunk.text) {
      newText += chunk.text;
    }

    // 累积 execution_steps
    let newExecutionSteps = [...(content.execution_steps || [])];
    
    // 如果后端返回了 execution_steps，直接使用
    if (chunk.execution_steps && Array.isArray(chunk.execution_steps)) {
      // 合并步骤（使用 Map 去重，以 timestamp 为 key）
      const stepsMap = new Map<number, ExecutionStep>();
      newExecutionSteps.forEach(step => {
        stepsMap.set(step.timestamp, step);
      });
      chunk.execution_steps.forEach((step: ExecutionStep) => {
        stepsMap.set(step.timestamp, step);
      });
      // 转换为数组并按 timestamp 排序
      newExecutionSteps = Array.from(stepsMap.values())
        .sort((a, b) => a.timestamp - b.timestamp);
    } else {
      // 流式响应时，从 thought_chain 和 tool_calls 构建 execution_steps
      // 用 chunk.id 作为时间戳，保证同一次请求内步骤顺序稳定
      const baseTs = typeof chunk.id === 'number' ? chunk.id : Date.now();
      const chunkAiId = chunk.ai_message_id || '';
      
      // 处理思考过程：按 ai_message_id 切断（同一次请求内可能多次 message_boundary）
      if (chunk.thought_chain) {
        let lastThinkingForAi: ExecutionStep | undefined;
        for (let i = newExecutionSteps.length - 1; i >= 0; i -= 1) {
          const s = newExecutionSteps[i];
          if (s.type === 'thinking' && (s as any)._ai_message_id === chunkAiId) {
            lastThinkingForAi = s;
            break;
          }
        }
        
        if (lastThinkingForAi) {
          lastThinkingForAi.content = (lastThinkingForAi.content || '') + chunk.thought_chain;
        } else {
          const step: ExecutionStep = {
            type: 'thinking',
            timestamp: baseTs,
            content: chunk.thought_chain,
          };
          // 私有字段：用于按 ai_message_id 切段（不参与渲染）
          (step as any)._ai_message_id = chunkAiId;
          newExecutionSteps.push(step);
        }
      }
      
      // 处理工具调用
      if (chunk.tool_calls && chunk.tool_calls.length > 0) {
        for (const tc of chunk.tool_calls) {
          const stepType: ExecutionStepType = tc.status === 'completed' || tc.status === 'error' 
            ? 'tool_result' 
            : 'tool_call';
          
          // 查找是否已有相同 id 的步骤
          const existingIndex = newExecutionSteps.findIndex(
            s => (s.type === 'tool_call' || s.type === 'tool_result') && s.tool_call?.id === tc.id
          );
          
          if (existingIndex >= 0) {
            // 更新现有步骤
            newExecutionSteps[existingIndex] = {
              type: stepType,
              timestamp: newExecutionSteps[existingIndex].timestamp,
              tool_call: { ...newExecutionSteps[existingIndex].tool_call, ...tc } as ToolCall,
            };
          } else {
            // 添加新步骤
            newExecutionSteps.push({
              type: stepType,
              timestamp: baseTs + newExecutionSteps.length,
              tool_call: tc,
            });
          }
        }
      }
    }

    return {
      content: {
        text: newText,
        execution_steps: newExecutionSteps,
      },
      role: 'assistant',
    };
  }
}
