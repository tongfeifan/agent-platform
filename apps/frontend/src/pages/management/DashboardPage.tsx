import { Typography, Card, Space, Button, Statistic, Row, Col, Empty } from 'antd';
import { PlusOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { useWorkspace } from '../../contexts/WorkspaceContext';
import { useAgents } from '../../hooks/useAgents';
import { usePermissions } from '../../hooks/usePermissions';
import { PermissionGuard } from '../../components/permissions/PermissionGuard';

const { Title, Text } = Typography;

export const DashboardPage = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { currentWorkspace } = useWorkspace();
  const { agents, isLoading } = useAgents(currentWorkspace?.id ?? null);
  const { canEdit } = usePermissions(currentWorkspace?.id ?? null);

  const publishedCount = agents.filter((agent) => agent.status === 'published').length;
  const draftCount = agents.filter((agent) => agent.status === 'draft').length;

  return (
    <div style={{ padding: '24px' }}>
      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        {/* Header */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <div>
            <Title level={2} style={{ margin: 0 }}>
              欢迎回来，{user?.username || '用户'}！
            </Title>
            <Text type="secondary">这是您的 Agent Platform 管理面板</Text>
          </div>
          <PermissionGuard
            requiredRole="developer"
            workspaceId={currentWorkspace?.id ?? null}
          >
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => navigate('/management/agents/new')}
              disabled={!canEdit || !currentWorkspace}
            >
              创建智能体
            </Button>
          </PermissionGuard>
        </div>

            {/* Workspace Info */}
        {currentWorkspace ? (
          <>
            <Card size="small">
              <Space direction="vertical" size="small" style={{ width: '100%' }}>
                <div>
                  <Title level={4} style={{ margin: 0 }}>
                    {currentWorkspace.name}
                  </Title>
                  {currentWorkspace.description && (
                    <Text type="secondary" style={{ display: 'block', marginTop: 4 }}>
                      {currentWorkspace.description}
                    </Text>
                  )}
                </div>
              </Space>
            </Card>

            {/* Statistics */}
            <Row gutter={12}>
              <Col span={8}>
                <Card size="small">
                  <Statistic
                    title="智能体总数"
                    value={agents.length}
                    loading={isLoading}
                  />
                </Card>
              </Col>
              <Col span={8}>
                <Card size="small">
                  <Statistic
                    title="已发布"
                    value={publishedCount}
                    valueStyle={{ color: '#3f8600' }}
                    loading={isLoading}
                  />
                </Card>
              </Col>
              <Col span={8}>
                <Card size="small">
                  <Statistic
                    title="草稿"
                    value={draftCount}
                    valueStyle={{ color: '#8c8c8c' }}
                    loading={isLoading}
                  />
                </Card>
              </Col>
            </Row>

            {/* Empty State */}
            {!isLoading && agents.length === 0 && (
              <Card size="small">
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description={
                    <Space direction="vertical" size="small" align="center">
                      <Text type="secondary">当前工作空间还没有智能体</Text>
                      <PermissionGuard
                        requiredRole="developer"
                        workspaceId={currentWorkspace.id}
                      >
                        <Button
                          type="primary"
                          icon={<PlusOutlined />}
                          onClick={() => navigate('/management/agents/new')}
                          disabled={!canEdit}
                        >
                          创建第一个智能体
                        </Button>
                      </PermissionGuard>
                    </Space>
                  }
                />
              </Card>
            )}
          </>
        ) : (
          <Card size="small">
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={
                <Text type="secondary">请从左侧边栏选择一个工作空间</Text>
              }
            />
          </Card>
        )}
      </Space>
    </div>
  );
};

