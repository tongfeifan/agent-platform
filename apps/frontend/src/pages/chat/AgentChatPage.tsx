import React, { Suspense, lazy, useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { Layout, Spin, Typography, Button, Input, Modal, Space, Tooltip, message, Drawer, Grid } from 'antd';
import { ArrowLeftOutlined, ShareAltOutlined, CopyOutlined, UnorderedListOutlined } from '@ant-design/icons';
import { useQueryClient } from '@tanstack/react-query';
import { ChatThreadSidebar } from '../../components/chat/ChatThreadSidebar';
import { getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey, useGetPublishedAgentDetailApiRuntimeAgentsAgentIdGet } from '../../api/runtime/agents/agents';

const { Content, Header, Sider } = Layout;
const { Title, Text, Link } = Typography;
const { useBreakpoint } = Grid;

const AgentChatV3 = lazy(() => import('../../components/agent/AgentChatV3'));

export const AgentChatPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const agentId = id ? parseInt(id, 10) : null;
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const [messageApi, messageContextHolder] = message.useMessage();
  const screens = useBreakpoint();
  const isSmallScreen = !screens.md;
  
  const { data: agent, isLoading: agentLoading } = useGetPublishedAgentDetailApiRuntimeAgentsAgentIdGet(agentId ?? 0);
  const [currentThreadId, setCurrentThreadId] = useState<string | null>(null);
  const [shareOpen, setShareOpen] = useState(false);
  const [shareText, setShareText] = useState('');
  const [threadListOpen, setThreadListOpen] = useState(false);
  const authors = agent?.authors ?? [];
  const visibleAuthors = isSmallScreen ? authors.slice(0, 1) : authors;

  // 核心逻辑：如果智能体未发布，则回退到 debug 模式进行测试
  const chatMode = agent?.status === 'published' ? 'published' : 'debug';

  // 刷新会话列表
  const refreshThreads = useCallback(() => {
    if (agentId) {
      // 刷新该智能体的所有会话列表（包括 debug 和 published 模式）
      queryClient.invalidateQueries({
        queryKey: getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey(agentId, { mode: 'debug' }),
      });
      queryClient.invalidateQueries({
        queryKey: getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey(agentId, { mode: 'published' }),
      });
    }
  }, [agentId, queryClient]);

  // 生成新的 threadId
  const generateNewThreadId = useCallback(() => {
    return crypto.randomUUID();
  }, []);

  // 处理切换 thread
  const handleThreadChange = useCallback(
    (threadId: string) => {
      setCurrentThreadId(threadId);
      setSearchParams((prev) => {
        const next = new URLSearchParams(prev);
        next.set('thread', threadId);
        return next;
      }, { replace: true });
    },
    [setSearchParams]
  );

  // 处理开启新对话
  const handleNewThread = useCallback(() => {
    const newId = generateNewThreadId();
    handleThreadChange(newId);
    // 开启新对话时，刷新侧边栏以确保显示最新的历史记录
    refreshThreads();
  }, [generateNewThreadId, refreshThreads, handleThreadChange]);

  // 初始加载
  useEffect(() => {
    if (currentThreadId) return;
    const fromUrl = searchParams.get('thread');
    if (fromUrl && fromUrl.trim()) {
      setCurrentThreadId(fromUrl);
      return;
    }
    handleNewThread();
  }, [currentThreadId, handleNewThread, searchParams]);

  if (agentLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: '#fff' }}>
        <Spin size="large" tip="正在加载智能体信息..." />
      </div>
    );
  }

  if (!agent) {
    return (
      <div style={{ padding: 48, textAlign: 'center', height: '100vh', background: '#fff' }}>
        <Title level={3}>未找到智能体</Title>
        <Button onClick={() => navigate('/')}>返回首页</Button>
      </div>
    );
  }

  const buildShareLink = () => {
    const origin = window.location.origin;
    return `${origin}/agents/${agent.id}/chat`;
  };

  const buildDefaultShareText = () => {
    const link = buildShareLink();
    return `快看看我在「摸鱼搭」发现的宝藏智能体：${agent.name}\n你试试，真的好用：${link}`;
  };

  const handleOpenShare = () => {
    setShareText(buildDefaultShareText());
    setShareOpen(true);
  };

  const handleCopyShare = async () => {
    const text = shareText.trim();
    if (!text) {
      messageApi.warning('分享文案不能为空');
      return;
    }

    try {
      await navigator.clipboard.writeText(text);
      messageApi.success('已复制到剪贴板');
    } catch {
      messageApi.error('复制失败：浏览器未授予剪贴板权限');
    }
  };

  const handleGoToAuthor = (username: string) => {
    navigate(`/u/${encodeURIComponent(username)}`);
  };

  return (
    <Layout style={{ height: '100vh', background: '#fff' }}>
      {messageContextHolder}
      {/* 侧边栏：对话列表（大屏展示，小屏用悬浮按钮 + Drawer） */}
      {!isSmallScreen && (
        <Sider
          width={280}
          theme="light"
          style={{ borderRight: '1px solid #f0f0f0', height: '100vh', overflow: 'hidden' }}
        >
          <ChatThreadSidebar
            agentId={agent.id}
            currentThreadId={currentThreadId}
            mode={chatMode}
            onThreadChange={handleThreadChange}
            onNewThread={handleNewThread}
          />
        </Sider>
      )}

      {/* 主聊天区域 */}
      <Layout style={{ background: '#fff', minHeight: 0 }}>
        <Header style={{ 
          height: 60, 
          padding: '0 24px', 
          display: 'flex', 
          alignItems: 'center', 
          justifyContent: 'space-between',
          borderBottom: '1px solid #f0f0f0',
          background: '#fff',
          lineHeight: '60px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <Button 
              type="text" 
              icon={<ArrowLeftOutlined />} 
              onClick={() => navigate('/')}
              style={{ fontSize: 16 }}
            />
            <div style={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
              <Title level={4} style={{ margin: 0, lineHeight: '22px' }}>
                {agent.name}
              </Title>
              {authors.length > 0 && (
                <Space size={4} wrap style={{ lineHeight: '16px' }}>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    作者：
                  </Text>
                  {visibleAuthors.map((author, idx) => (
                    <span key={author.id} style={{ display: 'inline-flex', alignItems: 'center' }}>
                      <Link
                        style={{ fontSize: 12 }}
                        onClick={(e) => {
                          e.preventDefault();
                          handleGoToAuthor(author.username);
                        }}
                      >
                        {author.nick_name}
                      </Link>
                      {idx < visibleAuthors.length - 1 && (
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {' / '}
                        </Text>
                      )}
                    </span>
                  ))}
                  {isSmallScreen && authors.length > 1 && (
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      等
                    </Text>
                  )}
                </Space>
              )}
            </div>
          </div>
          <div>
            <Tooltip title={agent.status === 'published' ? '一键分享' : '仅支持已发布智能体分享'}>
              <Button
                type="text"
                icon={<ShareAltOutlined />}
                onClick={handleOpenShare}
                disabled={agent.status !== 'published'}
              >
                分享
              </Button>
            </Tooltip>
          </div>
        </Header>
        
        <Content style={{ position: 'relative', overflow: 'hidden', flex: 1, minHeight: 0, display: 'flex' }}>
          {currentThreadId && (
            <Suspense
              fallback={
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
                  <Spin size="large" />
                </div>
              }
            >
              <div style={{ flex: 1, minHeight: 0 }}>
                <AgentChatV3
                  key={`${agent.id}-${currentThreadId}`}
                  agentId={agent.id}
                  threadId={currentThreadId}
                  mode={chatMode}
                  onMessageSuccess={refreshThreads}
                  onNewThread={handleNewThread}
                />
              </div>
            </Suspense>
          )}
        </Content>
      </Layout>

      <Modal
        title="分享这个智能体"
        open={shareOpen}
        onCancel={() => setShareOpen(false)}
        footer={
          <Space style={{ width: '100%', justifyContent: 'space-between' }}>
            <div style={{ color: 'rgba(0,0,0,0.45)' }}>复制后可直接粘贴到群聊/朋友圈</div>
            <Button type="primary" icon={<CopyOutlined />} onClick={handleCopyShare}>
              复制
            </Button>
          </Space>
        }
      >
        <Input.TextArea
          value={shareText}
          onChange={(e) => setShareText(e.target.value)}
          autoSize={{ minRows: 6, maxRows: 12 }}
        />
      </Modal>

      {isSmallScreen && (
        <>
          <Tooltip title="对话列表">
            <Button
              type="primary"
              shape="circle"
              icon={<UnorderedListOutlined />}
              onClick={() => setThreadListOpen(true)}
              style={{
                position: 'fixed',
                left: 16,
                bottom: 24,
                zIndex: 1000,
                boxShadow: '0 6px 18px rgba(0,0,0,0.12)',
              }}
            />
          </Tooltip>

          <Drawer
            title="对话列表"
            placement="left"
            open={threadListOpen}
            onClose={() => setThreadListOpen(false)}
            width={320}
            styles={{ body: { padding: 0 } }}
          >
            <ChatThreadSidebar
              agentId={agent.id}
              currentThreadId={currentThreadId}
              mode={chatMode}
              onThreadChange={(threadId) => {
                handleThreadChange(threadId);
                setThreadListOpen(false);
              }}
              onNewThread={() => {
                handleNewThread();
                setThreadListOpen(false);
              }}
            />
          </Drawer>
        </>
      )}
    </Layout>
  );
};
