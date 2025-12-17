import { Modal, Form, Input, Button } from 'antd';
import { useWorkspaces } from '../../hooks/useWorkspaces';
import { useState } from 'react';
import type { WorkspaceCreate } from '../../api/management/types';

interface WorkspaceCreateModalProps {
  open: boolean;
  onCancel: () => void;
  onSuccess?: () => void;
}

export const WorkspaceCreateModal = ({
  open,
  onCancel,
  onSuccess,
}: WorkspaceCreateModalProps) => {
  const [form] = Form.useForm();
  const { createWorkspace, isCreating } = useWorkspaces();
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      setLoading(true);

      const workspaceData: WorkspaceCreate = {
        name: values.name,
        description: values.description || undefined,
      };

      await createWorkspace(workspaceData);
      form.resetFields();
      onSuccess?.();
      onCancel();
    } catch (error) {
      // Form validation errors are handled by Ant Design
      if (error && typeof error === 'object' && 'errorFields' in error) {
        return;
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCancel = () => {
    form.resetFields();
    onCancel();
  };

  return (
    <Modal
      title="创建工作空间"
      open={open}
      onCancel={handleCancel}
      footer={[
        <Button key="cancel" onClick={handleCancel}>
          取消
        </Button>,
        <Button
          key="submit"
          type="primary"
          loading={loading || isCreating}
          onClick={handleSubmit}
        >
          创建
        </Button>,
      ]}
    >
      <Form form={form} layout="vertical">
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
      </Form>
    </Modal>
  );
};

