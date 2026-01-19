import { Card, Tag, Button, Typography, Space } from 'antd';
import { RocketOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import type { PublicAgentResponse } from '../../api/management/types';

const { Title, Paragraph, Text } = Typography;

interface FeaturedAgentCardProps {
  agent: PublicAgentResponse;
}

export const FeaturedAgentCard = ({ agent }: FeaturedAgentCardProps) => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  const handleUseNow = () => {
    const chatPath = `/agents/${agent.id}/chat`;
    if (isAuthenticated) {
      navigate(chatPath);
    } else {
      navigate(`/login?redirect=${encodeURIComponent(chatPath)}`);
    }
  };

  return (
    <Card 
      hoverable 
      style={{ height: '100%', display: 'flex', flexDirection: 'column' }}
      styles={{ body: { flex: 1, display: 'flex', flexDirection: 'column' } }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
        <Title level={4} style={{ margin: 0 }}>{agent.name}</Title>
        <Tag color="gold">精选</Tag>
      </div>

      <Paragraph ellipsis={{ rows: 2 }} type="secondary" style={{ minHeight: 44 }}>
        {agent.description || '暂无描述'}
      </Paragraph>

      <div style={{ marginBottom: 16 }}>
        {agent.tags?.map((tag) => (
          <Tag key={tag}>{tag}</Tag>
        ))}
      </div>

      {agent.example_questions && agent.example_questions.length > 0 && (
        <div style={{ background: '#fafafa', padding: 12, borderRadius: 8, marginBottom: 16, flex: 1 }}>
          <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 8 }}>示例问题：</Text>
          <Space direction="vertical" size={4} style={{ width: '100%' }}>
            {agent.example_questions.slice(0, 2).map((q, idx) => (
              <Text key={idx} style={{ fontSize: 13 }} ellipsis>• {q}</Text>
            ))}
          </Space>
        </div>
      )}

      <Button type="primary" block icon={<RocketOutlined />} onClick={handleUseNow} style={{ marginTop: 'auto' }}>
        立即使用
      </Button>
    </Card>
  );
};


