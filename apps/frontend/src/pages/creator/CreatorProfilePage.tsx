import { useParams, useNavigate } from 'react-router-dom';
import { Spin, Result, Layout, Typography, Button, Space, Avatar, Dropdown } from 'antd';
import { LoginOutlined, DashboardOutlined, UserOutlined } from '@ant-design/icons';
import { useGetCreatorPageApiManagementPublicCreatorsUsernameGet } from '../../api/management/public/public';
import { HeroSection } from '../../components/creator/HeroSection';
import { ContentTabs } from '../../components/creator/ContentTabs';
import { ConversionBar } from '../../components/creator/ConversionBar';
import { useAuth } from '../../hooks/useAuth';

const { Header, Content } = Layout;
const { Title } = Typography;

export const CreatorProfilePage = () => {
  const { username } = useParams<{ username: string }>();
  const navigate = useNavigate();
  const { data, isLoading, error, refetch } = useGetCreatorPageApiManagementPublicCreatorsUsernameGet(
    username || ''
  );

  const { isAuthenticated, user, logout } = useAuth();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const isOwner = isAuthenticated && user?.username === username;

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <Result
        status="404"
        title="Creator Not Found"
        subTitle="Sorry, the creator you visited does not exist."
        extra={<Button type="primary" onClick={() => navigate('/')}>Back Home</Button>}
      />
    );
  }

  return (
    <Layout style={{ minHeight: '100vh', background: '#fff' }}>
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
          zIndex: 1000
      }}>
        <div style={{ display: 'flex', alignItems: 'center', cursor: 'pointer' }} onClick={() => navigate('/')}>
            <img
                src="/vite.svg"
                alt="墨鱼搭"
                width={28}
                height={28}
                style={{ display: 'block', marginRight: 10 }}
            />
            <Title level={4} style={{ margin: 0 }}>墨鱼搭</Title>
        </div>
        <div>
            {isAuthenticated ? (
                <Space>
                    <Button type="text" icon={<DashboardOutlined />} onClick={() => navigate('/management')}>
                        控制台
                    </Button>
                    <Dropdown 
                        menu={{ 
                            items: [
                                { key: 'logout', label: '退出登录', onClick: handleLogout }
                            ] 
                        }}
                    >
                        <Avatar 
                            style={{ backgroundColor: '#1890ff', cursor: 'pointer' }} 
                            icon={<UserOutlined />}
                            src={user?.avatar_url}
                        >
                            {user?.nick_name?.[0]?.toUpperCase()}
                        </Avatar>
                    </Dropdown>
                </Space>
            ) : (
                <Button type="primary" icon={<LoginOutlined />} onClick={() => navigate('/login')}>
                    登录/注册
                </Button>
            )}
        </div>
      </Header>

      <Content style={{ marginTop: 64 }}>
        <div style={{ paddingBottom: 60 }}>
          <HeroSection 
            creator={data.creator} 
            isOwner={isOwner} 
            onProfileUpdate={refetch}
          />
          
          <ContentTabs 
            featuredAgents={data.featured_agents} 
            allAgents={data.all_agents} 
          />

          {!isOwner && <ConversionBar />}
       </div>
      </Content>
    </Layout>
  );
};
