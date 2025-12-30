import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Layout, Spin, Typography, Button } from 'antd';
import { ArrowLeftOutlined } from '@ant-design/icons';
import { useQueryClient } from '@tanstack/react-query';
import { ChatThreadSidebar } from '../../components/chat/ChatThreadSidebar';
import AgentChatV3 from '../../components/agent/AgentChatV3';
import { useAgent } from '../../hooks/useAgents';

const { Content, Header, Sider } = Layout;
const { Title } = Typography;

export const AgentChatPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const agentId = id ? parseInt(id, 10) : null;
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  
  const { agent, isLoading: agentLoading } = useAgent(agentId);
  const [currentThreadId, setCurrentThreadId] = useState<string | null>(null);

  // 核心逻辑：如果智能体未发布，则回退到 debug 模式进行测试
  const chatMode = agent?.status === 'published' ? 'published' : 'debug';

  // 刷新会话列表
  const refreshThreads = useCallback(() => {
    if (agentId) {
      // 刷新该智能体的所有会话列表（包括 debug 和 published 模式）
      queryClient.invalidateQueries({
        queryKey: [`/api/runtime/agents/${agentId}/threads`]
      });
    }
  }, [agentId, queryClient]);

  // 生成新的 threadId
  const generateNewThreadId = useCallback(() => {
    return crypto.randomUUID();
  }, []);

  // 处理切换 thread
  const handleThreadChange = (threadId: string) => {
    setCurrentThreadId(threadId);
  };

  // 处理开启新对话
  const handleNewThread = useCallback(() => {
    const newId = generateNewThreadId();
    setCurrentThreadId(newId);
    // 开启新对话时，刷新侧边栏以确保显示最新的历史记录
    refreshThreads();
  }, [generateNewThreadId, refreshThreads]);

  // 初始加载
  useEffect(() => {
    if (!currentThreadId) {
      handleNewThread();
    }
  }, [currentThreadId, handleNewThread]);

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

  return (
    <Layout style={{ height: '100vh', background: '#fff' }}>
      {/* 侧边栏：对话列表 */}
      <Sider width={280} theme="light" style={{ borderRight: '1px solid #f0f0f0' }}>
        <ChatThreadSidebar
          agentId={agent.id}
          currentThreadId={currentThreadId}
          mode={chatMode}
          onThreadChange={handleThreadChange}
          onNewThread={handleNewThread}
        />
      </Sider>

      {/* 主聊天区域 */}
      <Layout style={{ background: '#fff' }}>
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
            <Title level={4} style={{ margin: 0 }}>{agent.name}</Title>
          </div>
        </Header>
        
        <Content style={{ position: 'relative', overflow: 'hidden' }}>
          {currentThreadId && (
            <AgentChatV3
              key={`${agent.id}-${currentThreadId}`}
              agentId={agent.id}
              threadId={currentThreadId}
              mode={chatMode}
              onMessageSuccess={refreshThreads}
              onNewThread={handleNewThread}
            />
          )}
        </Content>
      </Layout>
    </Layout>
  );
};
