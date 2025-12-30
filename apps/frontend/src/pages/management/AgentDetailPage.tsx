import { Typography, Button, Space, Spin, Row, Col, Dropdown } from 'antd';
import type { MenuProps } from 'antd';
import {
  EditOutlined,
  DeleteOutlined,
  RocketOutlined,
  StopOutlined,
  MoreOutlined,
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

/**
 * 获取下一个正式版本号的 X.Y 部分
 * @param currentVersion 当前版本号，格式为 X.Y.Z
 * @returns 下一个正式版本号的 X.Y 部分（Y+1），如果格式无效返回 "1.1"
 */
const getNextReleaseMajorMinor = (currentVersion: string | null | undefined): string => {
  if (!currentVersion) return '1.1';
  const match = currentVersion.match(/^(\d+)\.(\d+)\.(\d+)$/);
  if (!match) return '1.1';
  const major = parseInt(match[1], 10);
  const minor = parseInt(match[2], 10);
  const nextMinor = minor + 1;
  return `${major}.${nextMinor}`;
};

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
  const [publishVersion, setPublishVersion] = useState<string>('');
  const prevAgentIdRef = useRef<number | null>(null);
  const [debugThreadId, setDebugThreadId] = useState<string | null>(null);

  const getOrCreateUuid = (): string => {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
      return crypto.randomUUID();
    }
    return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  };

  const debugThreadStorageKey = (id: number) => `agent-platform:debug-thread:${id}`;

  const loadDebugThreadId = (id: number): string | null => {
    try {
      return window.localStorage.getItem(debugThreadStorageKey(id));
    } catch {
      return null;
    }
  };

  const saveDebugThreadId = (id: number, threadId: string) => {
    try {
      window.localStorage.setItem(debugThreadStorageKey(id), threadId);
    } catch {
      // ignore (storage might be unavailable)
    }
  };

  // 当 agentId 变化时，刷新所有数据
  useEffect(() => {
    if (agentId !== null && agentId !== prevAgentIdRef.current) {
      prevAgentIdRef.current = agentId;
      // 刷新智能体基本信息
      refreshAgent();
    }
  }, [agentId, refreshAgent]);

  // 调试区：默认沿用本地保存的会话；首次才创建；支持“开启新对话”切换 thread
  useEffect(() => {
    if (agentId) {
      const stored = loadDebugThreadId(agentId);
      const next = stored || getOrCreateUuid();
      if (!stored) saveDebugThreadId(agentId, next);
      setDebugThreadId(next);
    } else {
      setDebugThreadId(null);
    }
  }, [agentId]);

  const handleNewDebugThread = () => {
    if (!agentId) return;
    const next = getOrCreateUuid();
    saveDebugThreadId(agentId, next);
    setDebugThreadId(next);
  };

  // 当打开发布模态框时，自动填充建议的版本号
  useEffect(() => {
    if (publishModalOpen && agent) {
      const suggestedVersion = getNextReleaseMajorMinor(agent.version);
      setPublishVersion(suggestedVersion);
    }
  }, [publishModalOpen, agent]);

  const handlePublish = () => {
    // 始终打开发布模态框
    setPublishModalOpen(true);
  };

  const handleUnpublish = async () => {
    if (!agent) return;
    try {
      await unpublishAgent(agent.id);
      refreshAgent();
    } catch (error) {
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
        }}
      >
        {/* Left Column - Config Form */}
        <Col xs={24} lg={14} style={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          {agentId && <AgentConfigEditor key={agentId} agentId={agentId} />}
        </Col>

        {/* Right Column - Chat Debug Area */}
        <Col xs={24} lg={10} style={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}>
          {agentId && (
            <div style={{ display: 'flex', flexDirection: 'column', minHeight: 0, height: '100%' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                <Title level={5} style={{ margin: 0 }}>
                  调试对话
                </Title>
                <Button onClick={handleNewDebugThread}>开启新对话</Button>
              </div>
              {debugThreadId && (
                <div style={{ flex: 1, minHeight: 0 }}>
                  <AgentChatV3
                    key={`${agentId}-${debugThreadId}`}
                    agentId={agentId}
                    mode="debug"
                    threadId={debugThreadId}
                  />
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
