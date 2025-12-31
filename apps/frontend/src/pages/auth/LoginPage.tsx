import { Card, Typography, Space, Grid } from 'antd';
import { useNavigate } from 'react-router-dom';
import { LoginForm } from '../../components/auth/LoginForm';

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

export const LoginPage = () => {
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const isSmallScreen = !screens.sm;

  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: isSmallScreen ? 'stretch' : 'center',
        minHeight: '100vh',
        background: isSmallScreen ? '#fff' : '#fafafa',
      }}
    >
      <Card
        style={{
          width: isSmallScreen ? '100%' : 480,
          height: isSmallScreen ? '100vh' : undefined,
          borderRadius: isSmallScreen ? 0 : undefined,
        }}
        styles={{
          body: {
            padding: isSmallScreen ? '24px 16px' : 40,
            height: isSmallScreen ? '100%' : undefined,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          },
        }}
      >
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div style={{ textAlign: 'center' }}>
            <Title 
              level={2} 
              style={{ 
                marginBottom: 8, 
                cursor: 'pointer',
                transition: 'color 0.2s'
              }}
              onClick={() => navigate('/')}
              onMouseEnter={(e) => {
                e.currentTarget.style.color = '#1890ff';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = 'inherit';
              }}
            >
              墨鱼搭
            </Title>
            <Text type="secondary">短信验证码登录 / 未注册将自动创建账号</Text>
          </div>
          <LoginForm />
        </Space>
      </Card>
    </div>
  );
};



