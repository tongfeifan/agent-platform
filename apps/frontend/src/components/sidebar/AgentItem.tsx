import { Typography, Tag } from 'antd';
import { useNavigate, useLocation } from 'react-router-dom';
import type { AgentResponse } from '../../api/management/types';

const { Text } = Typography;

interface AgentItemProps {
  agent: AgentResponse;
}

export const AgentItem = ({ agent }: AgentItemProps) => {
  const navigate = useNavigate();
  const location = useLocation();
  const isActive = location.pathname === `/management/agents/${agent.id}`;
  const isPublished = agent.status === 'published';

  const handleClick = () => {
    navigate(`/management/agents/${agent.id}`);
  };

  return (
    <div
      onClick={handleClick}
      style={{
        padding: '6px 0',
        marginBottom: '3px',
        cursor: 'pointer',
        backgroundColor: isActive ? '#f5f5f5' : 'transparent',
        border: isActive ? '1px solid #e8e8e8' : '1px solid transparent',
        transition: 'all 0.2s',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, paddingLeft: 16, paddingRight: 16 }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <Text
            strong={isActive}
            style={{ 
              fontSize: 13,
              color: isActive ? '#1890ff' : undefined,
            }}
            ellipsis
          >
            {agent.name}
          </Text>
        </div>
        {isPublished && (
          <Tag color="green" style={{ margin: 0, fontSize: 10, padding: '0 4px', lineHeight: '16px' }}>
            已发布
          </Tag>
        )}
      </div>
    </div>
  );
};

