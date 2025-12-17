import { Modal } from 'antd';
import { ExclamationCircleOutlined } from '@ant-design/icons';
import { useWorkspaces } from '../../hooks/useWorkspaces';
import type { WorkspaceResponse } from '../../api/management/types';

interface WorkspaceDeleteConfirmProps {
  open: boolean;
  workspace: WorkspaceResponse | null;
  onCancel: () => void;
  onSuccess?: () => void;
}

export const WorkspaceDeleteConfirm = ({
  open,
  workspace,
  onCancel,
  onSuccess,
}: WorkspaceDeleteConfirmProps) => {
  const { deleteWorkspace, isDeleting } = useWorkspaces();

  const handleOk = async () => {
    if (!workspace) return;

    try {
      await deleteWorkspace(workspace.id);
      onSuccess?.();
      onCancel();
    } catch (error) {
      // Error is handled by useWorkspaces hook
    }
  };

  return (
    <Modal
      title={
        <span>
          <ExclamationCircleOutlined style={{ color: '#ff4d4f', marginRight: 8 }} />
          删除工作空间
        </span>
      }
      open={open}
      onOk={handleOk}
      onCancel={onCancel}
      confirmLoading={isDeleting}
      okText="删除"
      cancelText="取消"
      okButtonProps={{ danger: true }}
    >
      <p>
        确定要删除工作空间 <strong>{workspace?.name}</strong> 吗？
      </p>
      <p style={{ color: '#ff4d4f', marginTop: 8 }}>
        此操作不可恢复，工作空间内的所有智能体也将被删除。
      </p>
    </Modal>
  );
};

