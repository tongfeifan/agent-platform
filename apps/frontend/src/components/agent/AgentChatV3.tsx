import React, { createContext, useContext, useEffect, useState } from 'react';
import {
  GlobalOutlined,
  PlusOutlined,
  SyncOutlined,
} from '@ant-design/icons';
import type { BubbleListProps } from '@ant-design/x';
import {
  Actions,
  Bubble,
  Sender,
  ThoughtChain,
  XProvider,
} from '@ant-design/x';
import XMarkdown from '@ant-design/x-markdown';
import type { MessageInfo } from '@ant-design/x-sdk';
import {
  useXChat,
} from '@ant-design/x-sdk';
import { Button, Flex, Popconfirm, Spin, Typography } from 'antd';

import { useAuth } from '../../hooks/useAuth';
import { useGetChatHistoryApiRuntimeAgentsAgentIdChathistoryGet } from '../../api/runtime/agents/agents';
import { getGetChatHistoryApiRuntimeAgentsAgentIdChathistoryGetQueryKey } from '../../api/runtime/agents/agents';

// 引入拆分后的模块
import type { ChatMessage, ExecutionStep } from '../../lib/chat/types';
import { AgentChatProvider, clearChatRunResumeState, getChatRunResumeState } from '../../lib/chat/provider';
import { convertHistoryToDefaultMessages, getThoughtChainItems } from '../../lib/chat/utils';

// 组件特定的类型定义
export interface AgentChatV3Props {
  agentId: number;
  threadId?: string; // 可选的会话 ID
  mode?: 'debug' | 'published'; // 运行模式：debug=编辑态配置，published=已发布配置
  onMessageSuccess?: () => void; // 消息发送成功后的回调
  onNewThread?: () => void; // 开启新对话（由外部管理 threadId）
}

// ==================== Style ====================
const styles = {
  layout: {
    width: '100%',
    height: '100%',
    display: 'flex',
    flexDirection: 'column' as const,
    background: '#ffffff',
    minHeight: 0,
  },
  chat: {
    flex: 1,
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
  aiHintWrap: {
    width: '100%',
    maxWidth: '840px',
    margin: '0 auto',
    textAlign: 'center' as const,
  },
  aiHintText: {
    display: 'block',
    fontSize: 12,
    lineHeight: '16px',
    marginTop: 8,
    userSelect: 'none' as const,
  },
};

// ==================== Context ====================
const ChatContext = createContext<{
  onReload?: ReturnType<typeof useXChat>['onReload'];
}>({} as const);

const MessageContext = createContext<{
  chatStatus?: MessageInfo<ChatMessage>['status'];
}>({} as const);

// ==================== Sub Components ====================

const Footer: React.FC<{
  id?: number | string;
  content: string;
  status?: MessageInfo<ChatMessage>['status'];
}> = ({ id, content, status }) => {
  const context = useContext(ChatContext);

  const Items = [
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

const AiGeneratedHint: React.FC = () => (
  <div style={styles.aiHintWrap}>
    <Typography.Text type="secondary" style={styles.aiHintText}>
      内容由AI生成,仅供参考
    </Typography.Text>
  </div>
);

// ==================== Main Component ====================
const AgentChatV3: React.FC<AgentChatV3Props> = ({
  agentId,
  threadId: propThreadId,
  mode = 'published',
  onMessageSuccess,
  onNewThread,
}) => {
  const { user, token } = useAuth();
  const threadId = propThreadId || user?.id?.toString() || 'anonymous';

  const [inputValue, setInputValue] = useState('');

  // ==================== Load Chat History ====================
  const chatHistoryParams = { thread_id: threadId, mode: mode };
  const {
    data: chatHistory,
    isLoading: chatHistoryLoading,
    isError: chatHistoryIsError,
    refetch: refetchChatHistory,
  } = useGetChatHistoryApiRuntimeAgentsAgentIdChathistoryGet(
    agentId,
    chatHistoryParams,
    {
      query: {
        queryKey: getGetChatHistoryApiRuntimeAgentsAgentIdChathistoryGetQueryKey(agentId, chatHistoryParams),
        enabled: !!agentId && !!threadId,
        staleTime: 5 * 60 * 1000, // 5分钟内不重新获取
      }, // queryKey 由 hook 内部自动生成
    }
  );

  // ==================== Provider ====================
  const provider = React.useMemo(
    () =>
      new AgentChatProvider(
        agentId,
        token,
        mode,
        threadId,
        window.location.origin // 使用当前 origin，实际请求使用相对路径通过 Vite 代理
      ),
    [agentId, token, mode, threadId]
  );

  // ==================== Chat Hook ====================
  const { onRequest, messages, isRequesting, abort, onReload, setMessages } = useXChat({
    provider,
    // 不使用 defaultMessages，因为历史消息是异步加载的
    requestPlaceholder: (requestParams) => ({
      content: { text: requestParams?.userAction === 'resume' ? '' : '正在思考...' },
      role: 'assistant',
    }),
    requestFallback: () => ({
      content: { text: '抱歉，发生了错误，请稍后重试。' },
      role: 'assistant',
    }),
  });

  // ==================== Refresh Sidebar Logic ====================
  const lastIsRequesting = React.useRef(isRequesting);
  useEffect(() => {
    // 当请求从 true 变为 false 时，认为消息发送成功（或结束）
    if (lastIsRequesting.current && !isRequesting) {
      onMessageSuccess?.();
    }
    lastIsRequesting.current = isRequesting;
  }, [isRequesting, onMessageSuccess]);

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

  // ==================== Resume SSE After Refresh ====================
  const resumeAttemptedRef = React.useRef(false);
  useEffect(() => {
    // 每个 thread 只尝试一次
    resumeAttemptedRef.current = false;
  }, [threadId, agentId, mode]);

  useEffect(() => {
    if (resumeAttemptedRef.current) return;
    if (!chatHistory?.messages || chatHistory.messages.length === 0) return;
    if (isRequesting) return;

    const runState = getChatRunResumeState(agentId, threadId, mode);
    if (!runState) return;

    const lastRole = chatHistory.messages[chatHistory.messages.length - 1]?.role;
    if (lastRole === 'assistant') {
      clearChatRunResumeState(agentId, threadId, mode);
      return;
    }

    resumeAttemptedRef.current = true;
    onRequest({
      userAction: 'resume',
      thread_id: threadId,
      run_id: runState.run_id,
      after_id: 0,
    });
  }, [agentId, threadId, mode, chatHistory, isRequesting, onRequest]);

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
            ? { text: content, execution_steps: [] }
            : ((content ?? {}) as { 
                text?: string; 
                execution_steps?: ExecutionStep[];
              });

        const executionSteps = normalized.execution_steps || [];
        const thoughtChainItems = getThoughtChainItems(executionSteps, status);

        return (
          <MessageContext.Provider value={{ chatStatus: status }}>
            <div>
              {thoughtChainItems.length > 0 && (
                <div style={{ marginBottom: 8 }}>
                  <ThoughtChain items={thoughtChainItems} />
                </div>
              )}
              {normalized.text && (
                <XMarkdown 
                  content={normalized.text}
                  streaming={{ hasNextChunk: status === 'updating', enableAnimation: true }}
                />
              )}
            </div>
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
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: 12,
                paddingInline: 24,
                paddingTop: 8,
                paddingBottom: 4,
                flexShrink: 0,
              }}
            >
              <Typography.Text type="secondary" style={{ userSelect: 'none' }}>
                {mode === 'debug' ? '调试模式' : '对话'}
              </Typography.Text>
              {onNewThread &&
                (mode === 'debug' ? (
                  <Popconfirm
                    title="开启新对话？"
                    description="将切换到新的会话线程。"
                    okText="开启"
                    cancelText="取消"
                    onConfirm={onNewThread}
                    disabled={isRequesting}
                  >
                    <Button icon={<PlusOutlined />} disabled={isRequesting} />
                  </Popconfirm>
                ) : (
                  <Button icon={<PlusOutlined />} onClick={onNewThread} disabled={isRequesting} />
                ))}
            </div>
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
              ) : chatHistoryLoading ? (
                <Flex
                  vertical
                  style={{
                    width: '100%',
                    height: '100%',
                    justifyContent: 'center',
                    alignItems: 'center',
                    paddingBottom: '10vh',
                  }}
                  gap={12}
                >
                  <Spin tip="正在加载历史记录..." />
                </Flex>
              ) : chatHistoryIsError ? (
                <Flex
                  vertical
                  style={{
                    width: '100%',
                    height: '100%',
                    justifyContent: 'center',
                    alignItems: 'center',
                    paddingBottom: '10vh',
                  }}
                  gap={12}
                >
                  <Typography.Text type="secondary">历史记录加载失败</Typography.Text>
                  <Button onClick={() => refetchChatHistory()} disabled={isRequesting}>
                    重试
                  </Button>
                </Flex>
              ) : (
                <Flex
                  vertical
                  style={{
                    width: '100%',
                    height: '100%',
                    justifyContent: 'center',
                    alignItems: 'center',
                    paddingBottom: '15vh', // 使其略微偏上
                  }}
                  gap={24}
                >
                  <div style={{ fontSize: 24, fontWeight: 600, color: '#1a1a1a' }}>
                    有什么我可以帮你的吗？
                  </div>
                  <div style={{ width: '100%', maxWidth: 720 }}>
                    <Sender
                      value={inputValue}
                      onSubmit={() => {
                        handleSend(inputValue);
                      }}
                      onChange={setInputValue}
                      loading={isRequesting}
                      placeholder="输入消息开始对话..."
                      style={{ 
                        boxShadow: '0 2px 12px rgba(0, 0, 0, 0.08)',
                        borderRadius: 12,
                        padding: '8px'
                      }}
                    />
                    <AiGeneratedHint />
                  </div>
                </Flex>
              )}
              </div>
            </div>

            {messages?.length > 0 && (
              <Flex
                vertical
                gap={0}
                justify="center"
                style={{
                  marginInline: 24,
                  paddingBottom: 24,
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
                <AiGeneratedHint />
              </Flex>
            )}
          </div>
        </div>
      </ChatContext.Provider>
    </XProvider>
  );
};

export default AgentChatV3;
