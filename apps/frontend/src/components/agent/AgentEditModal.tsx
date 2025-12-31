import { Modal, Form, Input, message } from 'antd';
import { useEffect } from 'react';
import { useAgents } from '../../hooks/useAgents';
import type { AgentResponse, AgentUpdate } from '../../api/management/types';
import { ZoomMarkdownEditor } from '../common/ZoomMarkdownEditor';

interface AgentEditModalProps {
  open: boolean;
  agent: AgentResponse | null;
  onCancel: () => void;
  onSuccess?: () => void;
}

export const AgentEditModal = ({ open, agent, onCancel, onSuccess }: AgentEditModalProps) => {
  const [form] = Form.useForm();
  const { updateAgent, isUpdating } = useAgents(agent?.workspace_id ?? null);

  useEffect(() => {
    if (open && agent) {
      form.setFieldsValue({
        name: agent.config?.name ?? agent.name,
        description: agent.config?.description ?? agent.description ?? '',
        instructions: agent.config?.instructions ?? '',
      });
    }
  }, [open, agent, form]);

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      if (!agent) {
        message.error('智能体信息不存在');
        return;
      }

      const updateData: AgentUpdate = {
        name: values.name,
        description: values.description,
        config: {
          name: values.name,
          description: values.description,
          instructions: values.instructions,
          tools: agent.config?.tools ?? [],
          subagents: agent.config?.subagents ?? [],
        },
      };

      await updateAgent(agent.id, updateData);
      form.resetFields();
      onCancel();
      onSuccess?.();
    } catch (error) {
      // Form validation errors are handled by Ant Design
      if (error && typeof error === 'object' && 'errorFields' in error) {
        return;
      }
      // Error is handled by useAgents hook
    }
  };

  return (
    <Modal
      title="编辑智能体"
      open={open}
      onOk={handleSubmit}
      onCancel={onCancel}
      confirmLoading={isUpdating}
      okText="保存"
      cancelText="取消"
    >
      <Form form={form} layout="vertical">
        <Form.Item
          name="name"
          label="智能体名称"
          rules={[{ required: true, message: '请输入智能体名称' }]}
        >
          <Input placeholder="请输入智能体名称" />
        </Form.Item>
        <Form.Item
          name="description"
          label="智能体描述"
          rules={[{ required: true, message: '请输入智能体描述' }]}
        >
          <Input.TextArea
            placeholder="请输入智能体描述"
            rows={3}
            showCount
            maxLength={1000}
          />
        </Form.Item>
        <Form.Item
          name="instructions"
          label="工作手册"
          rules={[{ required: true, message: '请输入工作手册' }]}
        >
          <ZoomMarkdownEditor
            placeholder="请输入智能体的系统提示词/工作手册"
            maxLength={10000}
            height={220}
          />
        </Form.Item>
      </Form>
    </Modal>
  );
};
