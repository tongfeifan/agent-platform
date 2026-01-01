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
import { auth } from '../../utils/cloudbase';

type ChatRunResumeState = {
  run_id: number;
  after_id: number;
  agent_id: number;
  thread_id: string;
  mode: 'debug' | 'published';
  created_at_ms: number;
};

const chatRunStorageKey = (agentId: number, threadId: string, mode: 'debug' | 'published'): string =>
  `chat_run_state:${agentId}:${threadId}:${mode}`;

const chatRunStateStorage = {
  get: (agentId: number, threadId: string, mode: 'debug' | 'published'): ChatRunResumeState | null => {
    try {
      const raw = sessionStorage.getItem(chatRunStorageKey(agentId, threadId, mode));
      if (!raw) return null;
      const parsed = JSON.parse(raw) as Partial<ChatRunResumeState>;
      if (typeof parsed.run_id !== 'number') return null;
      return {
        run_id: parsed.run_id,
        after_id: typeof parsed.after_id === 'number' ? parsed.after_id : 0,
        agent_id: agentId,
        thread_id: threadId,
        mode,
        created_at_ms: typeof parsed.created_at_ms === 'number' ? parsed.created_at_ms : Date.now(),
      };
    } catch {
      return null;
    }
  },
  set: (state: ChatRunResumeState): void => {
    try {
      sessionStorage.setItem(chatRunStorageKey(state.agent_id, state.thread_id, state.mode), JSON.stringify(state));
    } catch {
      // ignore
    }
  },
  remove: (agentId: number, threadId: string, mode: 'debug' | 'published'): void => {
    try {
      sessionStorage.removeItem(chatRunStorageKey(agentId, threadId, mode));
    } catch {
      // ignore
    }
  },
};

export class AgentChatRequest extends AbstractXRequestClass<ChatInput, ChatOutput> {
  agentId: number;
  token: string | null;
  mode: 'debug' | 'published';
  abortController: AbortController | null = null;
  _isRequesting = false;
  _activeRunId: number | null = null;
  _activeRunThreadId: string | null = null;
  _activeRunMode: 'debug' | 'published' | null = null;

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

      const refreshAccessToken = async (): Promise<string | null> => {
        try {
          const { accessToken } = await auth.getAccessToken();
          if (accessToken) {
            tokenStorage.set(accessToken);
            this.token = accessToken;
            return accessToken;
          }
        } catch {
          // ignore
        }
        return null;
      };

      try {
        const requestedMode = params.mode || this.mode || 'published';

        let runId = params.run_id;
        let initialAfterId = typeof params.after_id === 'number' ? params.after_id : 0;

        if (typeof runId !== 'number') {
          const headers: HeadersInit = {
            'Content-Type': 'application/json',
            Accept: 'application/json',
          };
          const currentToken = tokenStorage.get() || this.token;
          if (currentToken) {
            headers['Authorization'] = `Bearer ${currentToken}`;
          }

          // 1) 创建 run（后台执行，事件持久化到 DB，便于断线续传）
          const createRunUrl = `/api/runtime/agents/${this.agentId}/chat/runs`;
          let createResponse = await fetch(createRunUrl, {
            method: 'POST',
            headers,
            body: JSON.stringify({
              message: params.message,
              thread_id: params.thread_id,
              mode: requestedMode,
            }),
            signal: this.abortController.signal,
          });

          if (createResponse.status === 401) {
            const refreshed = await refreshAccessToken();
            if (refreshed) {
              const retryHeaders: HeadersInit = { ...headers, Authorization: `Bearer ${refreshed}` };
              createResponse = await fetch(createRunUrl, {
                method: 'POST',
                headers: retryHeaders,
                body: JSON.stringify({
                  message: params.message,
                  thread_id: params.thread_id,
                  mode: requestedMode,
                }),
                signal: this.abortController.signal,
              });
            }

            if (createResponse.status === 401) {
              tokenStorage.remove();
              const currentPath = window.location.pathname;
              if (currentPath !== '/login') {
                const redirect = encodeURIComponent(
                  window.location.pathname + window.location.search + window.location.hash
                );
                window.location.href = `/login?redirect=${redirect}`;
              }
              throw new Error('Not authenticated');
            }
          }

          if (!createResponse.ok) {
            throw new Error(`HTTP error! status: ${createResponse.status}`);
          }
          const createData = (await createResponse.json()) as { run_id?: number };
          runId = createData?.run_id;
          if (typeof runId !== 'number') {
            throw new Error('Invalid run_id');
          }
        }

        this._activeRunId = runId;
        this._activeRunThreadId = params.thread_id;
        this._activeRunMode = requestedMode;
        chatRunStateStorage.set({
          run_id: runId,
          after_id: initialAfterId,
          agent_id: this.agentId,
          thread_id: params.thread_id,
          mode: requestedMode,
          created_at_ms: Date.now(),
        });

        let accumulatedText = '';
        let accumulatedThoughtChain = '';
        const accumulatedToolCalls: ToolCall[] = [];
        let lastAiMessageId: string | undefined;
        let lastEventId = initialAfterId;
        let done = false;
        let lastPersistAtMs = 0;

        const persistAfterId = (afterId: number): void => {
          const now = Date.now();
          if (now - lastPersistAtMs < 250) return;
          lastPersistAtMs = now;
          chatRunStateStorage.set({
            run_id: runId,
            after_id: afterId,
            agent_id: this.agentId,
            thread_id: params.thread_id,
            mode: requestedMode,
            created_at_ms: now,
          });
        };

        const streamOnce = async (afterId: number, canRefresh = true): Promise<void> => {
          const streamUrl = new URL(`/api/runtime/chat/runs/${runId}/events`, window.location.origin);
          streamUrl.searchParams.set('after_id', String(afterId));
          streamUrl.searchParams.set('max_seconds', '55');

          const streamHeaders: HeadersInit = {
            Accept: 'text/event-stream',
          };
          const streamToken = tokenStorage.get() || this.token;
          if (streamToken) {
            streamHeaders['Authorization'] = `Bearer ${streamToken}`;
          }

          const response = await fetch(streamUrl.toString(), {
            method: 'GET',
            headers: streamHeaders,
            signal: this.abortController?.signal,
          });

          if (response.status === 401) {
            if (canRefresh) {
              const refreshed = await refreshAccessToken();
              if (refreshed) {
                await streamOnce(afterId, false);
                return;
              }
            }

            tokenStorage.remove();
            const currentPath = window.location.pathname;
            if (currentPath !== '/login') {
              const redirect = encodeURIComponent(
                window.location.pathname + window.location.search + window.location.hash
              );
              window.location.href = `/login?redirect=${redirect}`;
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
          let currentEventId = afterId;

          while (true) {
            const { done: readerDone, value } = await reader.read();

            if (readerDone) {
              break;
            }

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
              if (line.startsWith('id:')) {
                const idStr = line.slice(3).trim();
                const idNum = Number(idStr);
                if (Number.isFinite(idNum)) {
                  currentEventId = idNum;
                }
                continue;
              }

              if (!line.startsWith('data: ')) continue;
              const data = line.slice(6).trim();
              if (!data) continue;

              try {
                const parsed = JSON.parse(data) as Partial<ChatOutput> & {
                  tool_calls?: ToolCall[];
                  done?: boolean;
                  error?: { type?: string; message?: string };
                };

                // 更新 lastEventId（用于续传）
                if (currentEventId > lastEventId) {
                  lastEventId = currentEventId;
                  persistAfterId(lastEventId);
                }

                if (parsed.error?.message) {
                  const errText = `\n[Error: ${parsed.error.type || 'Error'}: ${parsed.error.message}]`;
                  accumulatedText += errText;
                  callbacks?.onUpdate?.({ text: errText }, new Headers());
                }
                if (parsed.done) {
                  done = true;
                  continue;
                }

                // 检测消息边界 - 新的 AI 消息开始
                if (parsed.message_boundary) {
                  callbacks?.onUpdate?.(
                    {
                      text: '',
                      thought_chain: '',
                      message_boundary: true,
                      ai_message_id: parsed.ai_message_id,
                    },
                    new Headers()
                  );
                }

                if (parsed.ai_message_id && parsed.ai_message_id !== lastAiMessageId) {
                  lastAiMessageId = parsed.ai_message_id;
                }

                if (parsed.text) {
                  accumulatedText += parsed.text;
                  callbacks?.onUpdate?.(
                    { text: parsed.text, ai_message_id: parsed.ai_message_id },
                    new Headers()
                  );
                }

                if (parsed.thought_chain) {
                  accumulatedThoughtChain += parsed.thought_chain;
                  callbacks?.onUpdate?.(
                    { text: '', thought_chain: parsed.thought_chain, ai_message_id: parsed.ai_message_id },
                    new Headers()
                  );
                }

                if (parsed.tool_calls && Array.isArray(parsed.tool_calls) && parsed.tool_calls.length > 0) {
                  accumulatedToolCalls.push(...parsed.tool_calls);
                  callbacks?.onUpdate?.(
                    { text: '', tool_calls: parsed.tool_calls, ai_message_id: parsed.ai_message_id },
                    new Headers()
                  );
                }

                if ((parsed as any).execution_steps && Array.isArray((parsed as any).execution_steps)) {
                  callbacks?.onUpdate?.(
                    { text: '', execution_steps: (parsed as any).execution_steps } as any,
                    new Headers()
                  );
                }
              } catch {
                accumulatedText += data;
                callbacks?.onUpdate?.({ text: data }, new Headers());
              }
            }
          }
        };

        // 2) 循环拉取 events：每次连接最多 55s（避免云网关 60s 强断）
        while (!done) {
          if (this.abortController?.signal.aborted) {
            break;
          }

          try {
            await streamOnce(lastEventId);
          } catch (e) {
            if (this.abortController?.signal.aborted) {
              break;
            }
            // 短暂退避后重连（避免断线风暴）
            await new Promise((r) => setTimeout(r, 300));
          }
        }

        this._isRequesting = false;
        if (done) {
          chatRunStateStorage.remove(this.agentId, params.thread_id, requestedMode);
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
        }
      } catch (error) {
        this._isRequesting = false;
        const requestedMode = params.mode || this.mode || 'published';
        chatRunStateStorage.remove(this.agentId, params.thread_id, requestedMode);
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
    if (this._activeRunId && this._activeRunThreadId && this._activeRunMode) {
      chatRunStateStorage.remove(this.agentId, this._activeRunThreadId, this._activeRunMode);
    }
    this._activeRunId = null;
    this._activeRunThreadId = null;
    this._activeRunMode = null;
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

    if (requestParams.userAction === 'resume') {
      return {
        message: '',
        thread_id: this.threadId,
        mode: requestParams.mode || this.mode,
        run_id: requestParams.run_id,
        after_id: typeof requestParams.after_id === 'number' ? requestParams.after_id : 0,
        ...(options?.params || {}),
        ...(requestParams || {}),
      } as ChatInput;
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

  transformLocalMessage(requestParams: Partial<ChatInput>): ChatMessage | ChatMessage[] {
    if (requestParams.userAction === 'resume') {
      return [];
    }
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

export const getChatRunResumeState = (
  agentId: number,
  threadId: string,
  mode: 'debug' | 'published'
): ChatRunResumeState | null => chatRunStateStorage.get(agentId, threadId, mode);

export const clearChatRunResumeState = (
  agentId: number,
  threadId: string,
  mode: 'debug' | 'published'
): void => chatRunStateStorage.remove(agentId, threadId, mode);
