import { Typography, Button, Space, Spin, Row, Col, Dropdown, Grid } from 'antd';
import type { MenuProps } from 'antd';
import {
  EditOutlined,
  DeleteOutlined,
  RocketOutlined,
  StopOutlined,
  MoreOutlined,
} from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import { Suspense, lazy, useState } from 'react';
import { useAgent, useAgents } from '../../hooks/useAgents';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { usePermissions } from '../../hooks/usePermissions';
import { AgentEditModal } from '../../components/agent/AgentEditModal';
import { useAgentDeleteConfirm } from '../../components/agent/AgentDeleteConfirm';
import { PermissionGuard } from '../../components/permissions/PermissionGuard';
import { Modal, Input } from 'antd';
import type { AgentPublish } from '../../api/management/types';
import { useSidebar } from '../../components/layout/sidebarContext';
import { useDebugThread } from '../../hooks/useDebugThread';
import { usePublishVersionSuggestion } from '../../hooks/usePublishVersionSuggestion';

const { Title } = Typography;
const { useBreakpoint } = Grid;

const AgentConfigEditor = lazy(async () => {
  const mod = await import('../../components/agent/AgentConfigEditor');
  return { default: mod.AgentConfigEditor };
});

const AgentChatV3 = lazy(() => import('../../components/agent/AgentChatV3'));

export const AgentDetailPage = () => {
  const { id } = useParams<{ id: string }>();
  const { collapsed } = useSidebar();
  const agentId = id ? parseInt(id, 10) : null;
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const isLargeScreen = !!screens.lg;
  const { currentWorkspace } = useWorkspace();
  const { agent, isLoading, refreshAgent } = useAgent(agentId);
  const { canEdit, canDelete, canPublish } = usePermissions(currentWorkspace?.id ?? null);
  const [editModalOpen, setEditModalOpen] = useState(false);
  const { handleDelete } = useAgentDeleteConfirm({ agent: agent ?? null, onDeleted: () => navigate('/management') });
  const { publishAgent, unpublishAgent, isPublishing, isUnpublishing } = useAgents(agent?.workspace_id ?? null);
  const [publishModalOpen, setPublishModalOpen] = useState(false);
  const suggestedPublishVersion = usePublishVersionSuggestion(agent?.version);
  const [publishVersion, setPublishVersion] = useState<string>('');
  const { debugThreadId, newDebugThread } = useDebugThread(agentId);

  const handlePublish = () => {
    // 始终打开发布模态框
    setPublishVersion(suggestedPublishVersion);
    setPublishModalOpen(true);
  };

  const handleUnpublish = async () => {
    if (!agent) return;
    try {
      await unpublishAgent(agent.id);
      refreshAgent();
    } catch {
      // Error handled by hook
    }
  };

  const handlePublishConfirm = async () => {
    if (!agent) return;

    try {
      // 如果用户输入了 X.Y，则拼接 .0；如果为空，则让后端自动生成
      const version = publishVersion.trim() ? `${publishVersion.trim()}.0` : undefined;
      const publishData: AgentPublish = {
        version,
      };
      await publishAgent(agent.id, publishData);
      setPublishModalOpen(false);
      setPublishVersion('');
      refreshAgent();
    } catch {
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
              icon={<RocketOutlined />}
              onClick={handlePublish}
              loading={isPublishing}
              disabled={!canPublish}
              type="primary"
            >
              发布
            </Button>
          </PermissionGuard>
          <Dropdown
            menu={{
              items: [
                ...(agent.status === 'published' && canPublish
                  ? [
                      {
                        key: 'unpublish',
                        label: '取消发布',
                        icon: <StopOutlined />,
                        onClick: handleUnpublish,
                        disabled: isUnpublishing,
                      },
                    ]
                  : []),
                ...(canDelete
                  ? [
                      {
                        key: 'delete',
                        label: '删除',
                        icon: <DeleteOutlined />,
                        danger: true,
                        onClick: handleDelete,
                      },
                    ]
                  : []),
              ] as MenuProps['items'],
            }}
            trigger={['click']}
            disabled={
              (agent.status !== 'published' || !canPublish) && !canDelete
            }
          >
            <Button
              icon={<MoreOutlined />}
              disabled={
                (agent.status !== 'published' || !canPublish) && !canDelete
              }
            />
          </Dropdown>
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
          alignItems: 'stretch',
          flexWrap: isLargeScreen ? 'nowrap' : 'wrap',
          overflowY: isLargeScreen ? 'hidden' : 'auto',
          overflowX: 'hidden',
        }}
      >
        {/* Left Column - Config Form */}
        <Col
          xs={24}
          lg={14}
          style={{
            display: 'flex',
            flexDirection: 'column',
            minHeight: 0,
            ...(isLargeScreen
              ? { height: '100%', maxHeight: '100%', overflowY: 'auto', overflowX: 'hidden' }
              : {}),
          }}
        >
          {agentId && (
            <Suspense
              fallback={
                <div style={{ textAlign: 'center', padding: '24px' }}>
                  <Spin />
                </div>
              }
            >
              <AgentConfigEditor key={agentId} agentId={agentId} />
            </Suspense>
          )}
        </Col>

        {/* Right Column - Chat Debug Area */}
        <Col
          xs={24}
          lg={10}
          style={{
            display: 'flex',
            flexDirection: 'column',
            minHeight: 0,
            ...(isLargeScreen
              ? { height: '100%', maxHeight: '100%', overflow: 'hidden' }
              : {}),
          }}
        >
          {agentId && (
            <div style={{ display: 'flex', flexDirection: 'column', minHeight: 0, height: '100%' }}>
              {debugThreadId && (
                <div style={{ flex: 1, minHeight: 0 }}>
                  <Suspense
                    fallback={
                      <div style={{ textAlign: 'center', padding: '24px' }}>
                        <Spin />
                      </div>
                    }
                  >
                    <AgentChatV3
                      key={`${agentId}-${debugThreadId}`}
                      agentId={agentId}
                      mode="debug"
                      threadId={debugThreadId}
                      onNewThread={newDebugThread}
                    />
                  </Suspense>
                </div>
              )}
            </div>
          )}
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
          setPublishVersion('');
        }}
        confirmLoading={isPublishing}
        okText="发布"
        cancelText="取消"
      >
        <div style={{ marginBottom: 16 }}>
          <label style={{ display: 'block', marginBottom: 8 }}>版本号：</label>
          <Space.Compact style={{ width: '100%' }}>
            <Input
              value={publishVersion}
              onChange={(e) => setPublishVersion(e.target.value)}
              placeholder="例如：1.1"
              style={{ flex: 1 }}
            />
            <div
              style={{
                padding: '4px 11px',
                background: '#f5f5f5',
                border: '1px solid #d9d9d9',
                borderLeft: 0,
                borderRadius: '0 6px 6px 0',
                display: 'flex',
                alignItems: 'center',
                color: '#8c8c8c',
              }}
            >
              .0
            </div>
          </Space.Compact>
          <div style={{ marginTop: 8, fontSize: '12px', color: '#8c8c8c' }}>
            留空将自动生成下一个正式版本号
          </div>
        </div>
      </Modal>
    </div>
  );
};
