import { Card, Typography, Tag, Space, Button } from 'antd';
import { MessageOutlined, CalendarOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import type { PublishedAgentResponse } from '../../api/runtime/types';

const { Title, Text, Paragraph } = Typography;

interface AgentCardProps {
  agent: PublishedAgentResponse;
}

export const AgentCard = ({ agent }: AgentCardProps) => {
  const navigate = useNavigate();
  const authorNames = agent.authors?.map((a) => a.nick_name).filter(Boolean).join(', ') || '-';

  const handleChatClick = () => {
    // 跳转到新的对话页面
    navigate(`/agents/${agent.id}/chat`);
  };

  return (
    <Card 
      hoverable 
      actions={[
        <Button type="text" icon={<MessageOutlined />} onClick={handleChatClick} block>
          开始对话
        </Button>
      ]}
    >
      <Space direction="vertical" size="small" style={{ width: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
          <Title level={5} style={{ margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '70%' }}>
            {agent.name}
          </Title>
          {agent.version && (
            <Tag color="blue">{agent.version}</Tag>
          )}
        </div>
        
        <Paragraph ellipsis={{ rows: 2 }} type="secondary" style={{ minHeight: 44, margin: 0 }}>
          {agent.description || '暂无描述'}
        </Paragraph>

        <Text type="secondary" style={{ fontSize: 12 }}>
          author: {authorNames}
        </Text>
        
        {agent.published_at && (
            <Text type="secondary" style={{ fontSize: 12 }}>
              <CalendarOutlined style={{ marginRight: 4 }} />
              {new Date(agent.published_at).toLocaleDateString('zh-CN')}
            </Text>
        )}
      </Space>
    </Card>
  );
};
