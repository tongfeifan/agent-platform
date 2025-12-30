import { Typography, Empty } from 'antd';
import { useMemo } from 'react';
import type { AgentResponse } from '../../api/management/types';
import { AgentItem } from './AgentItem';

const { Text } = Typography;

interface AgentsListProps {
  agents: AgentResponse[];
  searchQuery: string;
}

export const AgentsList = ({ agents, searchQuery }: AgentsListProps) => {
  const filteredAgents = useMemo(() => {
    if (!searchQuery.trim()) {
      return agents;
    }
    const query = searchQuery.toLowerCase();
    return agents.filter(
      (agent) => {
        const description = agent.config?.description ?? agent.description;
        return (
          agent.name.toLowerCase().includes(query) ||
          (description && description.toLowerCase().includes(query))
        );
      }
    );
  }, [agents, searchQuery]);

  if (filteredAgents.length === 0) {
    return (
      <div style={{ paddingLeft: 16, paddingRight: 16 }}>
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description={
            <Text type="secondary" style={{ fontSize: 12 }}>
              {searchQuery ? '未找到匹配的智能体' : '暂无智能体'}
            </Text>
          }
          style={{ padding: '12px 0' }}
        />
      </div>
    );
  }

  return (
    <div>
      {filteredAgents.map((agent) => (
        <AgentItem key={agent.id} agent={agent} />
      ))}
    </div>
  );
};
