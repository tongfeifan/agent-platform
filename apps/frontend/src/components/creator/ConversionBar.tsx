import { Button, Typography } from 'antd';
import { PlusOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

const { Text } = Typography;

export const ConversionBar = () => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  const handleCreate = () => {
    if (isAuthenticated) {
      navigate('/management/agents/new');
    } else {
      navigate('/login?redirect=/management/agents/new');
    }
  };

  return (
    <div style={{
      position: 'fixed',
      bottom: 0,
      left: 0,
      right: 0,
      background: '#fff',
      boxShadow: '0 -2px 8px rgba(0,0,0,0.06)',
      padding: '16px 24px',
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      gap: 24,
      zIndex: 100,
    }}>
      <Text strong style={{ fontSize: 16 }}>
        喜欢这些智能体？登录后 3 分钟创建并发布你的第一个
      </Text>
      <Button 
        type="primary" 
        shape="round" 
        icon={<PlusOutlined />} 
        onClick={handleCreate}
      >
        创建智能体
      </Button>
    </div>
  );
};


