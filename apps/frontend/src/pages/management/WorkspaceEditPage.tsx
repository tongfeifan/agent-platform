import { Typography, Form, Input, Button, Card, Space, Spin, Tabs } from 'antd';
import { ArrowLeftOutlined, SaveOutlined, DeleteOutlined, UserOutlined } from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { useWorkspaces } from '../../hooks/useWorkspaces';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { usePermissions } from '../../hooks/usePermissions';
import { getGetWorkspaceApiManagementWorkspacesWorkspaceIdGetQueryKey, useGetWorkspaceApiManagementWorkspacesWorkspaceIdGet } from '../../api/management/workspaces/workspaces';
import { WorkspaceDeleteConfirm } from '../../components/workspace/WorkspaceDeleteConfirm';
import { WorkspaceMembersTable } from '../../components/workspace/WorkspaceMembersTable';
import { WorkspaceMemberAddModal } from '../../components/workspace/WorkspaceMemberAddModal';
import { PermissionGuard } from '../../components/permissions/PermissionGuard';
import type { WorkspaceUpdate } from '../../api/management/types';

const { Title } = Typography;

export const WorkspaceEditPage = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const workspaceId = id ? parseInt(id, 10) : 0;
  const [form] = Form.useForm();
  const { refreshWorkspaces } = useWorkspace();
  const { updateWorkspace, isUpdating } = useWorkspaces();
  const { hasRole } = usePermissions(workspaceId);
  const [loading, setLoading] = useState(false);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [addMemberModalOpen, setAddMemberModalOpen] = useState(false);

  const {
    data: workspace,
    isLoading,
    error,
  } = useGetWorkspaceApiManagementWorkspacesWorkspaceIdGet(workspaceId, {
    query: {
      queryKey: getGetWorkspaceApiManagementWorkspacesWorkspaceIdGetQueryKey(workspaceId),
      enabled: workspaceId > 0,
    },
  });

  useEffect(() => {
    if (workspace) {
      form.setFieldsValue({
        name: workspace.name,
        description: workspace.description || '',
      });
    }
  }, [workspace, form]);

  const isOwner = hasRole('owner');

  const handleSubmit = async () => {
    if (!workspace) return;

    try {
      const values = await form.validateFields();
      setLoading(true);

      const updateData: WorkspaceUpdate = {
        name: values.name,
        description: values.description || undefined,
      };

      await updateWorkspace(workspace.id, updateData);
      refreshWorkspaces();
      navigate(-1);
    } catch (error) {
      // Form validation errors are handled by Ant Design
      if (error && typeof error === 'object' && 'errorFields' in error) {
        return;
      }
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = () => {
    setDeleteModalOpen(true);
  };

  const handleDeleteSuccess = () => {
    refreshWorkspaces();
    navigate(-1);
  };

  if (isLoading) {
    return (
      <div style={{ padding: '20px', textAlign: 'center' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (error || !workspace) {
    return (
      <div style={{ padding: '20px' }}>
        <Card size="small">
          <Title level={4}>工作空间不存在或您没有权限访问</Title>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)}>
            返回
          </Button>
        </Card>
      </div>
    );
  }

  if (!isOwner) {
    return (
      <div style={{ padding: '20px' }}>
        <Card size="small">
          <Title level={4}>您没有权限编辑此工作空间</Title>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)}>
            返回
          </Button>
        </Card>
      </div>
    );
  }

  return (
    <div style={{ padding: '20px' }}>
      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        <div>
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(-1)}
            style={{ marginBottom: '12px' }}
          >
            返回
          </Button>
          <Title level={2} style={{ margin: 0 }}>
            编辑工作空间
          </Title>
        </div>

        <Card size="small">
          <Tabs
            items={[
              {
                key: 'basic',
                label: '基本信息',
                children: (
                  <Form form={form} layout="vertical" onFinish={handleSubmit}>
                    <Form.Item
                      name="name"
                      label="工作空间名称"
                      rules={[
                        { required: true, message: '请输入工作空间名称' },
                        { max: 255, message: '工作空间名称不能超过255个字符' },
                      ]}
                    >
                      <Input placeholder="请输入工作空间名称" />
                    </Form.Item>
                    <Form.Item
                      name="description"
                      label="描述（可选）"
                      rules={[{ max: 1000, message: '描述不能超过1000个字符' }]}
                    >
                      <Input.TextArea
                        placeholder="请输入工作空间描述"
                        rows={4}
                        showCount
                        maxLength={1000}
                      />
                    </Form.Item>
                    <Form.Item>
                      <Space>
                        <Button
                          type="primary"
                          htmlType="submit"
                          icon={<SaveOutlined />}
                          loading={loading || isUpdating}
                        >
                          保存
                        </Button>
                        <Button
                          danger
                          icon={<DeleteOutlined />}
                          onClick={handleDelete}
                        >
                          删除
                        </Button>
                      </Space>
                    </Form.Item>
                  </Form>
                ),
              },
              {
                key: 'members',
                label: (
                  <span>
                    <UserOutlined />
                    成员管理
                  </span>
                ),
                children: workspace?.is_personal ? (
                  <div style={{ padding: '24px', textAlign: 'center' }}>
                    <Typography.Text type="secondary">
                      个人工作空间不支持成员管理
                    </Typography.Text>
                  </div>
                ) : (
                  <PermissionGuard
                    requiredRole="owner"
                    workspaceId={workspaceId}
                    fallback={
                      <div style={{ padding: '24px', textAlign: 'center' }}>
                        <Typography.Text type="secondary">
                          只有 OWNER 可以管理成员
                        </Typography.Text>
                      </div>
                    }
                  >
                    <Space direction="vertical" size="middle" style={{ width: '100%' }}>
                      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                        <Button
                          type="primary"
                          onClick={() => setAddMemberModalOpen(true)}
                        >
                          添加成员
                        </Button>
                      </div>
                      <WorkspaceMembersTable
                        workspaceId={workspaceId}
                        canManage={isOwner}
                      />
                    </Space>
                  </PermissionGuard>
                ),
              },
            ]}
          />
        </Card>
      </Space>

      <WorkspaceDeleteConfirm
        open={deleteModalOpen}
        workspace={workspace}
        onCancel={() => setDeleteModalOpen(false)}
        onSuccess={handleDeleteSuccess}
      />

      <WorkspaceMemberAddModal
        open={addMemberModalOpen}
        workspaceId={workspaceId}
        onCancel={() => setAddMemberModalOpen(false)}
        onSuccess={() => {
          // Members will be refreshed automatically by the table component
        }}
      />
    </div>
  );
};
