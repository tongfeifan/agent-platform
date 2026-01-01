import { Typography, Button, Space } from 'antd';
import { ThunderboltOutlined } from '@ant-design/icons';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { usePermissions } from '../../hooks/usePermissions';
import { PermissionGuard } from '../../components/permissions/PermissionGuard';
import { AgentCreateModal } from '../../components/agent/AgentCreateModal';

const { Title, Text } = Typography;

export const AgentCreatePage = () => {
  const { currentWorkspace } = useWorkspace();
  const { canEdit } = usePermissions(currentWorkspace?.id ?? null);
  const [manualModalOpen, setManualModalOpen] = useState(false);

  useEffect(() => {
    if (currentWorkspace && canEdit) {
      setManualModalOpen(true);
    }
  }, [currentWorkspace, canEdit]);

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
          创建智能体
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
          通过填写名称、描述和工作手册完成创建
        </Text>

        <div
          style={{
            width: '100%',
            marginBottom: 16,
            backgroundColor: '#fff',
            borderRadius: '12px',
            border: '1px solid #e8e8e8',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.04)',
            padding: '16px',
          }}
        >
          <Text type="secondary" style={{ display: 'block' }}>
            提示词创建（“描述你想要的智能体，我们自动生成配置”）暂未开放，请先使用手动创建。
          </Text>
          <div style={{ marginTop: 12 }}>
            <Space>
              <Button type="primary" onClick={() => setManualModalOpen(true)}>
                手动创建
              </Button>
              <Link to="/management/agents">返回列表</Link>
            </Space>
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
          打开手动创建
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
