import { Row, Col, Empty } from 'antd';
import { FeaturedAgentCard } from './FeaturedAgentCard';
import type { PublicAgentResponse } from '../../api/management/types';

interface FeaturedTabProps {
  agents: PublicAgentResponse[];
}

export const FeaturedTab = ({ agents }: FeaturedTabProps) => {
  if (!agents || agents.length === 0) {
    return <Empty description="暂无精选智能体" />;
  }

  return (
    <Row gutter={[24, 24]}>
      {agents.map((agent) => (
        <Col xs={24} md={12} lg={8} key={agent.id}>
          <FeaturedAgentCard agent={agent} />
        </Col>
      ))}
    </Row>
  );
};


