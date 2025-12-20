import { Card, Typography, Space } from 'antd';
import { Link } from 'react-router-dom';
import { RegisterForm } from '../../components/auth/RegisterForm';

const { Title, Text } = Typography;

export const RegisterPage = () => {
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
            <Text type="secondary">创建新账户</Text>
          </div>
          <RegisterForm />
          <div style={{ textAlign: 'center' }}>
            <Text>
              已有账户？ <Link to="/login">立即登录</Link>
            </Text>
          </div>
        </Space>
      </Card>
    </div>
  );
};




