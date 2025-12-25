import { Card, Typography, Space } from 'antd';
import { Link, useNavigate } from 'react-router-dom';
import { RegisterForm } from '../../components/auth/RegisterForm';

const { Title, Text } = Typography;

export const RegisterPage = () => {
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




