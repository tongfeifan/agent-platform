import { Typography, Row, Col, Empty, Spin, Button, Layout } from 'antd';
import { useGetPublishedAgentsApiRuntimeAgentsPublishedGet } from '../api/runtime/agents/agents';
import { AgentCard } from '../components/agent/AgentCard';
import { useAuth } from '../hooks/useAuth';
import { useLocation, useNavigate } from 'react-router-dom';
import { LoginOutlined, DashboardOutlined, PlusOutlined, ArrowDownOutlined } from '@ant-design/icons';
import { useRef } from 'react';

const { Title, Text } = Typography;
const { Header, Content } = Layout;

export const HomePage = () => {
  const { data: agents = [], isLoading } = useGetPublishedAgentsApiRuntimeAgentsPublishedGet();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const agentsRef = useRef<HTMLDivElement>(null);

  const scrollToAgents = () => {
    agentsRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleCreateClick = () => {
    if (isAuthenticated) {
      navigate('/management');
    } else {
      navigate('/login', { state: { from: location } });
    }
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
        <Header style={{ 
            background: '#fff', 
            padding: '0 24px', 
            height: 64, 
            display: 'flex', 
            alignItems: 'center', 
            justifyContent: 'space-between',
            boxShadow: '0 1px 2px 0 rgba(0, 0, 0, 0.03)',
            position: 'fixed',
            width: '100%',
            zIndex: 10
        }}>
            <div style={{ display: 'flex', alignItems: 'center' }}>
                <img
                    src="/vite.svg"
                    alt="墨鱼搭"
                    width={28}
                    height={28}
                    style={{ display: 'block', marginRight: 10 }}
                />
                <Title 
                    level={4} 
                    style={{ margin: 0, cursor: 'pointer' }}
                    onClick={() => navigate('/')}
                >
                    墨鱼搭
                </Title>
            </div>
            <div>
                {isAuthenticated ? (
                    <Button className="home-console-entry" type="text" icon={<DashboardOutlined />} onClick={() => navigate('/management')}>
                        进入控制台
                    </Button>
                ) : !isAuthenticated ? (
                    <Button type="text" icon={<LoginOutlined />} onClick={() => navigate('/login', { state: { from: location } })}>
                        登录
                    </Button>
                ) : null}
            </div>
        </Header>

        <Content style={{ marginTop: 64 }}>
	            <style>{`
	                @keyframes bounce {
	                    0%, 20%, 50%, 80%, 100% {transform: translateY(0);}
	                    40% {transform: translateY(-10px);}
	                    60% {transform: translateY(-5px);}
	                }
	                @media (max-width: 767px) {
	                    .home-hero { display: none !important; }
	                    .home-console-entry { display: none !important; }
	                }
	            `}</style>
            {/* Hero Section - 80vh */}
            <div
                className="home-hero"
                style={{ 
                    height: 'calc(80vh - 64px)', 
                    display: 'flex', 
                    flexDirection: 'column', 
                    justifyContent: 'center', 
                    alignItems: 'center',
                    background: 'linear-gradient(180deg, #fff 0%, #f0f2f5 100%)',
                    textAlign: 'center',
                    padding: '0 24px',
                    position: 'relative'
                }}>
                    <div style={{ maxWidth: 800 }}>
                        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 12 }}>
                            <img
                                src="/vite.svg"
                                alt="墨鱼搭"
                                width={84}
                                height={84}
                                style={{ display: 'block' }}
                            />
                        </div>
                        <Title level={1} style={{ fontSize: '3rem', marginBottom: 24 }}>
                            “每个人，都值得拥有一个'专属智能体助手'”
                        </Title>
                        <Text type="secondary" style={{ fontSize: '1.2rem', display: 'block', marginBottom: 48 }}>
                            拒绝代码，拒绝复杂，拒绝运维。你的专属智能体助手，三分钟上线，摸鱼从此开始。
                        </Text>
                        <Button 
                            type="primary" 
                            size="large" 
                            shape="round"
                            icon={<PlusOutlined />} 
                            style={{ height: 56, padding: '0 48px', fontSize: 18 }}
                            onClick={handleCreateClick}
                        >
                            {isAuthenticated ? '创建我的智能体' : '立即开始'}
                        </Button>
                    </div>
                    
                    <div 
                        style={{ 
                            position: 'absolute', 
                            bottom: 40, 
                            cursor: 'pointer',
                            animation: 'bounce 2s infinite'
                        }}
                        onClick={scrollToAgents}
                    >
	                        <div style={{ marginBottom: 8, color: '#888' }}>发现更多</div>
	                        <ArrowDownOutlined style={{ fontSize: 24, color: '#888' }} />
	                    </div>
	                </div>

	            {/* Agents List Section */}
	            <div ref={agentsRef} style={{ padding: '64px 24px', background: '#f0f2f5', minHeight: '60vh' }}>
	                <div style={{ maxWidth: 1200, margin: '0 auto' }}>
                    <Title level={3} style={{ marginBottom: 32, textAlign: 'center' }}>
                        精选智能体
                    </Title>

                    {isLoading ? (
                        <div style={{ textAlign: 'center', padding: 48 }}>
                            <Spin size="large" />
                        </div>
                    ) : agents.length > 0 ? (
                        <Row gutter={[24, 24]}>
                            {agents.map((agent) => (
                                <Col xs={24} sm={12} md={8} lg={6} key={agent.id}>
                                    <AgentCard agent={agent} />
                                </Col>
                            ))}
                        </Row>
                    ) : (
                        <Empty
                            image={Empty.PRESENTED_IMAGE_SIMPLE}
                            description="暂无已发布的智能体"
                        />
                    )}
                </div>
            </div>
        </Content>
    </Layout>
  );
};
