import { Card, Typography, Descriptions, Tag, Space } from 'antd';
import { CalendarOutlined } from '@ant-design/icons';
import type { AgentResponse } from '../../api/management/types';
import { AgentStatus } from '../../api/management/types/agentStatus';

const { Title, Text } = Typography;

interface AgentDetailProps {
  agent: AgentResponse;
}

const STATUS_CONFIG: Record<AgentStatus, { color: string; text: string }> = {
  draft: {
    color: 'default',
    text: '草稿',
  },
  published: {
    color: 'green',
    text: '已发布',
  },
  archived: {
    color: 'orange',
    text: '已归档',
  },
};

export const AgentDetail = ({ agent }: AgentDetailProps) => {
  const statusConfig = STATUS_CONFIG[agent.status];

  return (
    <Space direction="vertical" size="middle" style={{ width: '100%' }}>
      <Card size="small">
        <Space direction="vertical" size="small" style={{ width: '100%' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Title level={4} style={{ margin: 0 }}>
              {agent.name}
            </Title>
            <Tag color={statusConfig.color}>{statusConfig.text}</Tag>
          </div>

          {agent.description && (
            <Text type="secondary" style={{ display: 'block' }}>
              {agent.description}
            </Text>
          )}

          <Descriptions column={2} size="small" bordered>
            <Descriptions.Item label="ID">{agent.id}</Descriptions.Item>
            <Descriptions.Item label="工作空间 ID">{agent.workspace_id}</Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag color={statusConfig.color}>{statusConfig.text}</Tag>
            </Descriptions.Item>
            {agent.version && (
              <Descriptions.Item label="版本">{agent.version}</Descriptions.Item>
            )}
            {agent.published_at && (
              <Descriptions.Item label="发布时间">
                <Space>
                  <CalendarOutlined />
                  {new Date(agent.published_at).toLocaleString('zh-CN')}
                </Space>
              </Descriptions.Item>
            )}
            <Descriptions.Item label="创建时间">
              <Space>
                <CalendarOutlined />
                {new Date(agent.created_at).toLocaleString('zh-CN')}
              </Space>
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              <Space>
                <CalendarOutlined />
                {new Date(agent.updated_at).toLocaleString('zh-CN')}
              </Space>
            </Descriptions.Item>
          </Descriptions>
        </Space>
      </Card>

      {agent.config && (
        <Card title="配置信息" size="small">
          <pre style={{ background: '#f5f5f5', padding: 12, borderRadius: 4, overflow: 'auto', margin: 0 }}>
            {JSON.stringify(agent.config, null, 2)}
          </pre>
        </Card>
      )}
    </Space>
  );
};

