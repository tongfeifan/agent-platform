import { Typography, Input, Button, Select, Space, message } from 'antd';
import { ThunderboltOutlined, ArrowUpOutlined } from '@ant-design/icons';
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { useWorkspace } from '../../contexts/WorkspaceContext';
import { useAgents } from '../../hooks/useAgents';
import { usePermissions } from '../../hooks/usePermissions';
import { PermissionGuard } from '../../components/permissions/PermissionGuard';
import { AgentCreateModal } from '../../components/agent/AgentCreateModal';
import { QUERY_KEYS } from '../../constants';
import type { AgentCreate } from '../../api/management/types';

const { Title, Text } = Typography;
const { TextArea } = Input;

const MODEL_OPTIONS = [
  { value: 'sonnet-4.5', label: 'Sonnet 4.5' },
  { value: 'sonnet-4', label: 'Sonnet 4' },
  { value: 'sonnet-3.5', label: 'Sonnet 3.5' },
];

export const AgentCreatePage = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { currentWorkspace } = useWorkspace();
  const { createAgent, isCreating, refreshAgents } = useAgents(currentWorkspace?.id ?? null);
  const { canEdit } = usePermissions(currentWorkspace?.id ?? null);
  const [description, setDescription] = useState('');
  const [selectedModel, setSelectedModel] = useState('sonnet-4.5');
  const [manualModalOpen, setManualModalOpen] = useState(false);

  const handleCreate = async () => {
    if (!description.trim()) {
      message.warning('请描述您想要创建的智能体');
      return;
    }

    if (!currentWorkspace) {
      message.error('请先选择工作空间');
      return;
    }

    if (!canEdit) {
      message.error('您没有权限创建智能体');
      return;
    }

    try {
      // 从描述中提取名称（取前50个字符作为名称）
      const name = description.trim().slice(0, 50) || '新智能体';

      const agentData: AgentCreate = {
        name,
        description: description.trim(),
        workspace_id: currentWorkspace.id,
      };

      const newAgent = await createAgent(agentData);
      // 等待列表刷新完成后再导航，确保新智能体在列表中并自动选中
      await refreshAgents();
      navigate(`/management/agents/${newAgent.id}`);
    } catch (error) {
      // Error is handled by useAgents hook
    }
  };

  if (!currentWorkspace) {
    return (
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          minHeight: '60vh',
          padding: '24px',
        }}
      >
        <Text type="secondary">请先选择工作空间</Text>
      </div>
    );
  }

  return (
    <PermissionGuard
      requiredRole="developer"
      workspaceId={currentWorkspace.id}
      fallback={
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: '60vh',
            padding: '24px',
          }}
        >
          <Text type="secondary">您没有权限创建智能体</Text>
        </div>
      }
    >
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          minHeight: '60vh',
          padding: '24px 20px',
          maxWidth: '800px',
          margin: '0 auto',
        }}
      >
        {/* Icon */}
        <div style={{ marginBottom: 16 }}>
          <ThunderboltOutlined
            style={{
              fontSize: 48,
              color: '#1890ff',
            }}
          />
        </div>

        {/* Title */}
        <Title
          level={2}
          style={{
            textAlign: 'center',
            marginBottom: 6,
            fontWeight: 600,
          }}
        >
          告诉我们您想要创建的智能体
        </Title>

        {/* Subtitle */}
        <Text
          type="secondary"
          style={{
            textAlign: 'center',
            marginBottom: 24,
            fontSize: 16,
            display: 'block',
          }}
        >
          描述您希望智能体做什么，我们将逐步引导您完成创建
        </Text>

        {/* Input Container */}
        <div
          style={{
            width: '100%',
            position: 'relative',
            marginBottom: 16,
            backgroundColor: '#fff',
            borderRadius: '12px',
            border: '1px solid #e8e8e8',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.04)',
          }}
        >
          <TextArea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="描述您想要构建的智能体..."
            autoSize={{ minRows: 6, maxRows: 12 }}
            bordered={false}
            style={{
              fontSize: 16,
              padding: '16px',
              paddingBottom: '60px',
              resize: 'none',
            }}
            onPressEnter={(e) => {
              if (e.shiftKey) {
                return;
              }
              e.preventDefault();
              handleCreate();
            }}
          />

          {/* Bottom Controls */}
          <div
            style={{
              position: 'absolute',
              bottom: 12,
              left: 12,
              right: 12,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              paddingTop: '8px',
              borderTop: '1px solid #f0f0f0',
            }}
          >
            {/* Model Selector */}
            <Select
              value={selectedModel}
              onChange={setSelectedModel}
              style={{ width: 150 }}
              bordered={false}
              options={MODEL_OPTIONS.map((option) => ({
                value: option.value,
                label: (
                  <Space>
                    <span
                      style={{
                        fontSize: 14,
                        fontWeight: 600,
                        color: '#1890ff',
                      }}
                    >
                      A
                    </span>
                    {option.label}
                  </Space>
                ),
              }))}
            />

            {/* Submit Button */}
            <Button
              type="primary"
              shape="circle"
              icon={<ArrowUpOutlined />}
              onClick={handleCreate}
              loading={isCreating}
              disabled={!description.trim()}
              style={{
                width: 40,
                height: 40,
                backgroundColor: description.trim() ? '#52c41a' : '#d9d9d9',
                borderColor: description.trim() ? '#52c41a' : '#d9d9d9',
                boxShadow: description.trim()
                  ? '0 2px 4px rgba(82, 196, 26, 0.2)'
                  : 'none',
              }}
              onMouseEnter={(e) => {
                if (description.trim()) {
                  e.currentTarget.style.backgroundColor = '#73d13d';
                  e.currentTarget.style.borderColor = '#73d13d';
                }
              }}
              onMouseLeave={(e) => {
                if (description.trim()) {
                  e.currentTarget.style.backgroundColor = '#52c41a';
                  e.currentTarget.style.borderColor = '#52c41a';
                }
              }}
            />
          </div>
        </div>

        {/* Manual Create Link */}
        <Link
          to="#"
          onClick={(e) => {
            e.preventDefault();
            setManualModalOpen(true);
          }}
          style={{
            color: '#1890ff',
            textDecoration: 'underline',
            fontSize: 14,
          }}
        >
          改为手动创建
        </Link>

        {/* Manual Create Modal */}
        <AgentCreateModal
          open={manualModalOpen}
          onCancel={() => setManualModalOpen(false)}
          onSuccess={() => {
            setManualModalOpen(false);
          }}
        />
      </div>
    </PermissionGuard>
  );
};

