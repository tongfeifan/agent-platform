import { Card, Typography, Space } from 'antd';
import { useNavigate } from 'react-router-dom';
import { LoginForm } from '../../components/auth/LoginForm';

const { Title, Text } = Typography;

export const LoginPage = () => {
  const navigate = useNavigate();

  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        minHeight: '100vh',
        background: '#fafafa',
      }}
    >
      <Card style={{ width: 480, padding: '40px' }}>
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




