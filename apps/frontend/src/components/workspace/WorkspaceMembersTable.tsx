import { Table, Button, Space, Select, Popconfirm, Spin } from 'antd';
import { DeleteOutlined } from '@ant-design/icons';
import type { ColumnType } from 'antd/es/table';
import type { WorkspaceMemberDetailResponse } from '../../api/management/types';
import { WorkspaceRoleBadge } from './WorkspaceRoleBadge';
import { useWorkspaceMembers } from '../../hooks/useWorkspaceMembers';
import { useAuth } from '../../contexts/AuthContext';
import { WorkspaceRole } from '../../api/management/types/workspaceRole';

interface WorkspaceMembersTableProps {
  workspaceId: number;
  canManage: boolean;
}

export const WorkspaceMembersTable = ({
  workspaceId,
  canManage,
}: WorkspaceMembersTableProps) => {
  const { members, isLoading, updateMemberRole, removeMember, isUpdating, isRemoving } =
    useWorkspaceMembers(workspaceId);
  const { user } = useAuth();

  const handleRoleChange = async (
    userId: number,
    newRole: WorkspaceRole
  ) => {
    try {
      await updateMemberRole(userId, { role: newRole });
    } catch (error) {
      // Error handled by hook
    }
  };

  const handleRemove = async (userId: number) => {
    try {
      await removeMember(userId);
    } catch (error) {
      // Error handled by hook
    }
  };

  const columns: ColumnType<WorkspaceMemberDetailResponse>[] = [
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: '全名',
      dataIndex: 'full_name',
      key: 'full_name',
      render: (fullName: WorkspaceMemberDetailResponse['full_name']) => {
        if (!fullName) return '-';
        if (typeof fullName === 'string') return fullName;
        return fullName.first_name && fullName.last_name
          ? `${fullName.first_name} ${fullName.last_name}`
          : fullName.first_name || fullName.last_name || '-';
      },
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      render: (role: WorkspaceMemberDetailResponse['role']) => (
        <WorkspaceRoleBadge role={role} />
      ),
    },
    {
      title: '加入时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) =>
        new Date(date).toLocaleString('zh-CN', {
          year: 'numeric',
          month: '2-digit',
          day: '2-digit',
          hour: '2-digit',
          minute: '2-digit',
        }),
    },
  ];

  if (canManage) {
    columns.push({
      title: '操作',
      key: 'action',
      render: (_: unknown, record: WorkspaceMemberDetailResponse) => {
        const isCurrentUser = user?.id === record.user_id;
        const isOwner = record.role === 'owner';

        return (
          <Space>
            <Select
              value={record.role}
              onChange={(value) => handleRoleChange(record.user_id, value)}
              disabled={isUpdating || isRemoving || isCurrentUser || isOwner}
              style={{ width: 120 }}
            >
              <Select.Option value="viewer">VIEWER</Select.Option>
              <Select.Option value="developer">DEVELOPER</Select.Option>
              <Select.Option value="owner">OWNER</Select.Option>
            </Select>
            <Popconfirm
              title="确定要移除该成员吗？"
              description="移除后该成员将无法访问此工作空间"
              onConfirm={() => handleRemove(record.user_id)}
              okText="确定"
              cancelText="取消"
              disabled={isCurrentUser || isOwner}
            >
              <Button
                danger
                size="small"
                icon={<DeleteOutlined />}
                disabled={isRemoving || isCurrentUser || isOwner}
                loading={isRemoving}
              >
                移除
              </Button>
            </Popconfirm>
          </Space>
        );
      },
    });
  }

  if (isLoading) {
    return (
      <div style={{ textAlign: 'center', padding: '24px' }}>
        <Spin />
      </div>
    );
  }

  return (
    <Table
      columns={columns}
      dataSource={members}
      rowKey="id"
      pagination={{
        pageSize: 10,
        showSizeChanger: true,
        showTotal: (total) => `共 ${total} 个成员`,
      }}
    />
  );
};

