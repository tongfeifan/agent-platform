import React, { createContext, memo, useContext, useEffect, useState } from 'react';
import {
  GlobalOutlined,
  SyncOutlined,
} from '@ant-design/icons';
import type { BubbleListProps } from '@ant-design/x';
import {
  Actions,
  Bubble,
  Sender,
  Think,
  ThoughtChain,
  XProvider,
} from '@ant-design/x';
import XMarkdown, { type ComponentProps } from '@ant-design/x-markdown';
import type { MessageInfo, TransformMessage, XRequestOptions } from '@ant-design/x-sdk';
import {
  AbstractChatProvider,
  AbstractXRequestClass,
  useXChat,
} from '@ant-design/x-sdk';
import { Flex, Pagination } from 'antd';

import { useAuth } from '../../contexts/AuthContext';
import { useGetChatHistoryApiRuntimeAgentsAgentIdChathistoryGet } from '../../api/runtime/agents/agents';
import type { ChatMessage as ApiChatMessage } from '../../api/runtime/types';

// ==================== Types ====================

interface AgentChatV3Props {
  agentId: number;
}

interface ChatInput {
  message: string;
  thread_id: string;
  userAction?: string;
}

interface ChatOutput {
  text: string;
  thought_chain?: string; // 新增：思维链数据
}

interface ChatMessage {
  content: { text: string; ext_text?: string };
  role: string;
}

// ==================== Style ====================
const styles = {
  layout: {
    width: '100%',
    height: '100%',
    display: 'flex',
    flexDirection: 'column' as const,
    background: '#ffffff',
  },
  chat: {
    height: 'calc(100vh - 140px)', // keep chat within viewport; adjust as needed for page chrome
    maxHeight: 'calc(100vh - 140px)',
    width: '100%',
    boxSizing: 'border-box' as const,
    display: 'flex',
    flexDirection: 'column' as const,
    paddingBlock: '24px',
    justifyContent: 'space-between',
    // Allow children with overflow to scroll inside flex containers
    minHeight: 0,
    overflow: 'hidden',
  },
  chatList: {
    display: 'flex',
    flex: 1,
    flexDirection: 'column' as const,
    alignItems: 'center',
    width: '100%',
    minHeight: 0,
    overflow: 'hidden', // Constrain height so Bubble.List can scroll internally
  },
  sender: {
    width: '100%',
    maxWidth: '840px',
    margin: '0 auto',
  },
};

// ==================== Request & Provider ====================

class AgentChatRequest extends AbstractXRequestClass<ChatInput, ChatOutput> {
  agentId: number;
  token: string | null;
  abortController: AbortController | null = null;
  _isRequesting = false;

  constructor(agentId: number, token: string | null, baseURL: string, options: XRequestOptions<ChatInput, ChatOutput>) {
    super(baseURL, options);
    this.agentId = agentId;
    this.token = token;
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

    fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        message: params.message,
        thread_id: params.thread_id,
      }),
      signal: this.abortController.signal,
    })
      .then((response) => {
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

        const processStream = async (): Promise<void> => {
          try {
            while (true) {
              const { done, value } = await reader.read();

              if (done) {
                this._isRequesting = false;
                callbacks?.onSuccess(
                  [{ text: accumulatedText, thought_chain: accumulatedThoughtChain }],
                  new Headers()
                );
                break;
              }

              buffer += decoder.decode(value, { stream: true });
              const lines = buffer.split('\n');
              buffer = lines.pop() || '';

              for (const line of lines) {
                if (line.startsWith('data: ')) {
                  const data = line.slice(6).trim();
                  if (data) {
                    try {
                      const parsed = JSON.parse(data);
                      if (parsed.text) {
                        accumulatedText += parsed.text;
                        callbacks?.onUpdate?.({ text: parsed.text }, new Headers());
                      }
                      if (parsed.thought_chain) {
                        accumulatedThoughtChain += parsed.thought_chain;
                        // 关键：必须把 thought_chain 也通过 onUpdate 往下游派发，
                        // 否则 transformMessage/contentRender 拿不到 ext_text，自然也不会展示思考过程
                        callbacks?.onUpdate?.(
                          { text: '', thought_chain: parsed.thought_chain } as ChatOutput,
                          new Headers()
                        );
                      }
                    } catch (e) {
                      // 如果不是JSON，可能是纯文本
                      accumulatedText += data;
                      callbacks?.onUpdate?.({ text: data }, new Headers());
                    }
                  }
                }
              }
            }
          } catch (error) {
            this._isRequesting = false;
            callbacks?.onError(error as Error);
          }
        };

        processStream();
      })
      .catch((error) => {
        this._isRequesting = false;
        callbacks?.onError(error);
      });
  }

  abort(): void {
    if (this.abortController) {
      this.abortController.abort();
      this.abortController = null;
    }
  }
}

class AgentChatProvider extends AbstractChatProvider<ChatMessage, ChatInput, ChatOutput> {
  agentId: number;
  token: string | null;
  threadId: string;

  constructor(agentId: number, token: string | null, threadId: string, baseURL: string) {
    super({
      request: new AgentChatRequest(agentId, token, baseURL, {}),
    });
    this.agentId = agentId;
    this.token = token;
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
        ...(options?.params || {}),
        ...(requestParams || {}),
      } as ChatInput;
    }

    return {
      message: requestParams.message || '',
      thread_id: this.threadId,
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
        content: originMessage?.content || { text: '' },
        role: 'assistant',
      };
    }

    const content = originMessage?.content || { text: '', ext_text: '' };
    const nextText = content.text + (chunk.text || '');
    const nextExtText = (content.ext_text || '') + (chunk.thought_chain || '');
    return {
      content: {
        text: nextText,
        ext_text: nextExtText,
      },
      role: 'assistant',
    };
  }
}

// ==================== Context ====================
const ChatContext = createContext<{
  onReload?: ReturnType<typeof useXChat>['onReload'];
}>({} as const);

const MessageContext = createContext<{
  chatStatus?: MessageInfo<ChatMessage>['status'];
}>({} as const);

// ==================== Sub Components ====================
const ThinkComponent = memo((props: ComponentProps) => {
  const [title, setTitle] = useState('深度思考中...');
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState(true);
  const { chatStatus } = useContext(MessageContext);

  useEffect(() => {
    if (props.streamStatus === 'done') {
      setTitle('深度思考完成');
      setLoading(false);
      // 思考完成后自动折叠
      setExpanded(false);
    } else if (chatStatus === 'abort') {
      setTitle('思考已中止');
      setLoading(false);
    } else if (chatStatus === 'error') {
      setTitle('思考出错');
      setLoading(false);
    }
  }, [props.streamStatus, chatStatus]);

  return (
    <Think
      title={title}
      loading={loading}
      expanded={expanded}
      onExpand={setExpanded}
    >
      {props.children}
    </Think>
  );
});

const Footer: React.FC<{
  id?: number | string;
  content: string;
  status?: MessageInfo<ChatMessage>['status'];
}> = ({ id, content, status }) => {
  const context = useContext(ChatContext);

  const Items = [
    {
      key: 'pagination',
      actionRender: <Pagination simple total={1} pageSize={1} />,
    },
    {
      key: 'retry',
      label: '重新生成',
      icon: <SyncOutlined />,
      onItemClick: () => {
        if (id) {
          context?.onReload?.(id, {
            userAction: 'retry',
          });
        }
      },
    },
    {
      key: 'copy',
      actionRender: <Actions.Copy text={content} />,
    },
  ];

  return status !== 'updating' && status !== 'loading' ? (
    <div style={{ display: 'flex' }}>{id && <Actions items={Items} />}</div>
  ) : null;
};

// ==================== Helper Functions ====================
/**
 * 将 API 返回的聊天历史消息转换为 useXChat 需要的格式
 */
const convertHistoryToDefaultMessages = (
  apiMessages: ApiChatMessage[]
): Array<{ id: number | string; message: ChatMessage; status: 'success' }> => {
  return apiMessages.map((apiMsg, index) => {
    const content = apiMsg.content as { text?: string; ext_text?: string };
    return {
      id: `history-${index}`, // 为历史消息生成唯一 ID
      message: {
        content: {
          text: content.text || '',
          ext_text: content.ext_text || '',
        },
        role: apiMsg.role,
      },
      status: 'success' as const,
    };
  });
};

// ==================== Main Component ====================
const AgentChatV3: React.FC<AgentChatV3Props> = ({ agentId }) => {
  const { user, token } = useAuth();
  const threadId = user?.id?.toString() || 'anonymous';

  const [inputValue, setInputValue] = useState('');

  // ==================== Load Chat History ====================
  const { data: chatHistory } = useGetChatHistoryApiRuntimeAgentsAgentIdChathistoryGet(
    agentId,
    { thread_id: threadId },
    {
      query: {
        enabled: !!agentId && !!threadId,
        staleTime: 5 * 60 * 1000, // 5分钟内不重新获取
      } as any, // queryKey 由 hook 内部自动生成
    }
  );

  // ==================== Provider ====================
  const provider = React.useMemo(
    () =>
      new AgentChatProvider(
        agentId,
        token,
        threadId,
        window.location.origin // 使用当前 origin，实际请求使用相对路径通过 Vite 代理
      ),
    [agentId, token, threadId]
  );

  // ==================== Chat Hook ====================
  const { onRequest, messages, isRequesting, abort, onReload, setMessages } = useXChat({
    provider,
    // 不使用 defaultMessages，因为历史消息是异步加载的
    requestPlaceholder: () => ({
      content: { text: '正在思考...' },
      role: 'assistant',
    }),
    requestFallback: () => ({
      content: { text: '抱歉，发生了错误，请稍后重试。' },
      role: 'assistant',
    }),
  });

  // ==================== Load History Messages ====================
  // 使用 useMemo 确保只在数据变化时计算历史消息
  const defaultMessages = React.useMemo(() => {
    if (chatHistory?.messages && chatHistory.messages.length > 0) {
      return convertHistoryToDefaultMessages(chatHistory.messages);
    }
    return undefined;
  }, [chatHistory]);

  // 当历史消息准备好且当前没有消息时，设置历史消息
  useEffect(() => {
    if (defaultMessages && messages.length === 0) {
      setMessages(defaultMessages);
    }
  }, [defaultMessages, messages.length, setMessages]);

  // ==================== Event Handlers ====================
  const handleSend = (value: string) => {
    if (!value.trim()) return;

    onRequest({
      message: value,
      thread_id: threadId,
    });
    setInputValue('');
  };

  // ==================== ThoughtChain Config ====================
  const ThoughtChainConfig = {
    loading: {
      title: '智能体执行中',
      status: 'loading' as const,
    },
    updating: {
      title: '智能体执行中',
      status: 'loading' as const,
    },
    success: {
      title: '智能体执行完成',
      status: 'success' as const,
    },
    error: {
      title: '执行失败',
      status: 'error' as const,
    },
    abort: {
      title: '已经终止',
      status: 'abort' as const,
    },
  };

  // ==================== Role Config ====================
  const role: BubbleListProps['role'] = {
    assistant: {
      placement: 'start',
      header: (_, { status }) => {
        const config = ThoughtChainConfig[status as keyof typeof ThoughtChainConfig];
        return config ? (
          <ThoughtChain.Item
            style={{
              marginBottom: 8,
            }}
            status={config.status}
            variant="solid"
            icon={<GlobalOutlined />}
            title={config.title}
          />
        ) : null;
      },
      footer: (content, { status, key }) => {
        const text =
          typeof content === 'string'
            ? content
            : (content as { text?: string } | null | undefined)?.text ?? '';
        return <Footer content={text} status={status} id={key} />;
      },
      contentRender: (content, { status }) => {
        const normalized =
          typeof content === 'string'
            ? { text: content, ext_text: '' }
            : ((content ?? {}) as { text?: string; ext_text?: string });
        const markdownText = `${normalized.ext_text ? `<think>\n\n${normalized.ext_text}${normalized.text ? '\n\n</think>\n\n' : ''}` : ''}${normalized.text || ''}`;
        return (
          <MessageContext.Provider value={{ chatStatus: status }}>
            <XMarkdown
              content={markdownText as string}
              components={{
                think: ThinkComponent,
              }}
              streaming={{ hasNextChunk: status === 'updating', enableAnimation: true }}
            />
          </MessageContext.Provider>
        );
      },
    },
    user: {
      placement: 'end',
      contentRender: (content) => {
        const text =
          typeof content === 'string'
            ? content
            : (content as { text?: string } | null | undefined)?.text ?? '';
        return <XMarkdown content={text} />;
      },
    },
  };

  // ==================== Render ====================
  return (
    <XProvider>
      <ChatContext.Provider value={{ onReload }}>
        <div style={styles.layout}>
          <div style={styles.chat}>
            <div style={styles.chatList}>
              <div style={{ width: '100%', height: '100%', minHeight: 0, display: 'flex', overflow: 'hidden' }}>
              {messages?.length ? (
                <Bubble.List
                  items={messages?.map((i) => ({
                    content: i.message.content,
                    role: i.message.role,
                    status: i.status,
                    loading: i.status === 'loading',
                    key: i.id,
                  }))}
                  autoScroll
                  styles={{
                    bubble: {
                      maxWidth: 840,
                    },
                  }}
                  role={role}
                  style={{ flex: 1, overflow: 'auto' }}
                />
              ) : (
                <Flex
                  vertical
                  style={{
                    maxWidth: 840,
                    height: '100%',
                    justifyContent: 'center',
                    alignItems: 'center',
                  }}
                  gap={16}
                >
                  <div style={{ fontSize: 16, color: '#666' }}>
                    开始与智能体对话
                  </div>
                </Flex>
              )}
              </div>
            </div>

            <Flex
              vertical
              gap={12}
              justify="center"
              style={{
                marginInline: 24,
              }}
            >
              <Sender
                value={inputValue}
                onSubmit={() => {
                  handleSend(inputValue);
                }}
                onChange={setInputValue}
                onCancel={() => {
                  abort();
                }}
                loading={isRequesting}
                style={styles.sender}
                placeholder="输入消息..."
              />
            </Flex>
          </div>
        </div>
      </ChatContext.Provider>
    </XProvider>
  );
};

export default AgentChatV3;