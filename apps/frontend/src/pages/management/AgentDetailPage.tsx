import { Typography, Button, Space, Spin, Row, Col } from 'antd';
import {
  EditOutlined,
  DeleteOutlined,
  RocketOutlined,
  StopOutlined,
} from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import { useState, useEffect, useRef } from 'react';
import { useAgent, useAgents } from '../../hooks/useAgents';
import { useWorkspace } from '../../contexts/WorkspaceContext';
import { usePermissions } from '../../hooks/usePermissions';
import { AgentConfigEditor } from '../../components/agent/AgentConfigEditor';
import AgentChatV3 from '../../components/agent/AgentChatV3';
import { AgentEditModal } from '../../components/agent/AgentEditModal';
import { useAgentDeleteConfirm } from '../../components/agent/AgentDeleteConfirm';
import { PermissionGuard } from '../../components/permissions/PermissionGuard';
import { Modal, Input } from 'antd';
import type { AgentPublish } from '../../api/management/types';

const { Title } = Typography;

import { useSidebar } from '../../components/layout/Sidebar';

export const AgentDetailPage = () => {
  const { id } = useParams<{ id: string }>();
  const { collapsed } = useSidebar();
  const agentId = id ? parseInt(id, 10) : null;
  const navigate = useNavigate();
  const { currentWorkspace } = useWorkspace();
  const { agent, isLoading, refreshAgent } = useAgent(agentId);
  const { canEdit, canDelete, canPublish } = usePermissions(currentWorkspace?.id ?? null);
  const [editModalOpen, setEditModalOpen] = useState(false);
  const { handleDelete } = useAgentDeleteConfirm({ agent: agent ?? null, onDeleted: () => navigate('/management') });
  const { publishAgent, unpublishAgent, isPublishing, isUnpublishing } = useAgents(agent?.workspace_id ?? null);
  const [publishModalOpen, setPublishModalOpen] = useState(false);
  const [publishVersion, setPublishVersion] = useState('1.0.0');
  const prevAgentIdRef = useRef<number | null>(null);

  // 当 agentId 变化时，刷新所有数据
  useEffect(() => {
    if (agentId !== null && agentId !== prevAgentIdRef.current) {
      prevAgentIdRef.current = agentId;
      // 刷新智能体基本信息
      refreshAgent();
    }
  }, [agentId, refreshAgent]);

  const handlePublish = async () => {
    if (!agent) return;

    if (agent.status === 'published') {
      // Unpublish
      try {
        await unpublishAgent(agent.id);
        refreshAgent();
      } catch (error) {
        // Error handled by hook
      }
    } else {
      // Show publish modal
      setPublishModalOpen(true);
    }
  };

  const handlePublishConfirm = async () => {
    if (!agent) return;

    try {
      const publishData: AgentPublish = {
        version: publishVersion,
      };
      await publishAgent(agent.id, publishData);
      setPublishModalOpen(false);
      setPublishVersion('1.0.0');
      refreshAgent();
    } catch (error) {
      // Error handled by hook
    }
  };

  if (isLoading) {
    return (
      <div style={{ padding: '24px', textAlign: 'center' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!agent) {
    return (
      <div style={{ padding: '24px', textAlign: 'center' }}>
        <Title level={4}>智能体不存在</Title>
      </div>
    );
  }

  return (
    <div
      style={{
        padding: '20px',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
      }}
    >
      {/* Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 16,
          paddingBottom: 12,
          borderBottom: '1px solid #e8e8e8',
          flexShrink: 0,
          paddingLeft: collapsed ? 48 : 0,
          transition: 'padding-left 0.2s',
        }}
      >
        <div>
          <Title level={2} style={{ margin: 0 }}>
            {agent.name}
          </Title>
          <Space style={{ marginTop: 6 }} size="small">
            <span style={{ color: '#8c8c8c' }}>
              状态：{agent.status === 'published' ? '已发布' : '未发布'}
            </span>
            {agent.version && (
              <>
                <span style={{ color: '#8c8c8c' }}>·</span>
                <span style={{ color: '#8c8c8c' }}>版本：{agent.version}</span>
              </>
            )}
          </Space>
        </div>
        <Space>
          <PermissionGuard
            requiredRole="developer"
            workspaceId={currentWorkspace?.id ?? null}
          >
            <Button
              icon={<EditOutlined />}
              onClick={() => setEditModalOpen(true)}
              disabled={!canEdit}
            >
              编辑
            </Button>
            <Button
              icon={agent.status === 'published' ? <StopOutlined /> : <RocketOutlined />}
              onClick={handlePublish}
              loading={isPublishing || isUnpublishing}
              disabled={!canPublish}
            >
              {agent.status === 'published' ? '取消发布' : '发布'}
            </Button>
          </PermissionGuard>
          <PermissionGuard
            requiredRole="owner"
            workspaceId={currentWorkspace?.id ?? null}
          >
            <Button
              danger
              icon={<DeleteOutlined />}
              onClick={handleDelete}
              disabled={!canDelete}
            >
              删除
            </Button>
          </PermissionGuard>
        </Space>
      </div>

      {/* Content - Left/Right Layout */}
      <Row
        gutter={16}
        style={{
          flex: 1,
          marginTop: 16,
          minHeight: 0,
          display: 'flex',
        }}
      >
        {/* Left Column - Config Form */}
        <Col xs={24} lg={14} style={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          {agentId && <AgentConfigEditor key={agentId} agentId={agentId} />}
        </Col>

        {/* Right Column - Chat Debug Area */}
        <Col xs={24} lg={10} style={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          {agentId && <AgentChatV3 key={agentId} agentId={agentId} />}
        </Col>
      </Row>

      {/* Modals */}
      <AgentEditModal
        open={editModalOpen}
        agent={agent}
        onCancel={() => setEditModalOpen(false)}
        onSuccess={() => {
          refreshAgent();
          setEditModalOpen(false);
        }}
      />

      <Modal
        title="发布智能体"
        open={publishModalOpen}
        onOk={handlePublishConfirm}
        onCancel={() => {
          setPublishModalOpen(false);
          setPublishVersion('1.0.0');
        }}
        confirmLoading={isPublishing}
        okText="发布"
        cancelText="取消"
      >
        <div style={{ marginBottom: 16 }}>
          <label style={{ display: 'block', marginBottom: 8 }}>版本号：</label>
          <Input
            value={publishVersion}
            onChange={(e) => setPublishVersion(e.target.value)}
            placeholder="例如：1.0.0"
          />
        </div>
      </Modal>
    </div>
  );
};

