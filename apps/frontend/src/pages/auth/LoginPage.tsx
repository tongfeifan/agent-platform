import { Card, Typography, Space } from 'antd';
import { Link } from 'react-router-dom';
import { LoginForm } from '../../components/auth/LoginForm';

const { Title, Text } = Typography;

export const LoginPage = () => {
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
            <Title level={2} style={{ marginBottom: 8 }}>
              Agent Platform
            </Title>
            <Text type="secondary">登录您的账户</Text>
          </div>
          <LoginForm />
          <div style={{ textAlign: 'center' }}>
            <Text>
              还没有账户？ <Link to="/register">立即注册</Link>
            </Text>
          </div>
        </Space>
      </Card>
    </div>
  );
};




