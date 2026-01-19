import { useState } from 'react';
import { Segmented, Card, Typography, Empty } from 'antd';
import type { PublicAgentResponse } from '../../api/management/types';

const { Text } = Typography;

interface PreviewTabProps {
  agents: PublicAgentResponse[];
}

export const PreviewTab = ({ agents }: PreviewTabProps) => {
  const [selectedId, setSelectedId] = useState<number | string>(
    agents.length > 0 ? agents[0].id : ''
  );

  if (!agents || agents.length === 0) {
    return <Empty description="暂无精选智能体预览" />;
  }

  const selectedAgent = agents.find(a => a.id === selectedId) || agents[0];

  return (
    <div style={{ padding: '24px 0' }}>
      <div style={{ marginBottom: 24, textAlign: 'center' }}>
        <Segmented
          options={agents.map(a => ({ label: a.name, value: a.id }))}
          value={selectedId}
          onChange={setSelectedId}
        />
      </div>

      <Card title={`${selectedAgent.name} - 能力演示`}>
        <div style={{ 
          background: '#f5f5f5', 
          padding: 20, 
          borderRadius: 8, 
          fontFamily: 'monospace',
          whiteSpace: 'pre-wrap',
          minHeight: 200,
          lineHeight: 1.6
        }}>
          {selectedAgent.example_dialogue ? (
             selectedAgent.example_dialogue
          ) : (
            <Text type="secondary">该智能体暂无对话预览。</Text>
          )}
        </div>
      </Card>
    </div>
  );
};


