import { Modal, Form, Input, message } from 'antd';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { useAgents } from '../../hooks/useAgents';
import { useNavigate } from 'react-router-dom';
import type { AgentCreate } from '../../api/management/types';
import { ZoomMarkdownEditor } from '../common/ZoomMarkdownEditor';

interface AgentCreateModalProps {
  open: boolean;
  onCancel: () => void;
  onSuccess?: () => void;
}

export const AgentCreateModal = ({ open, onCancel, onSuccess }: AgentCreateModalProps) => {
  const [form] = Form.useForm();
  const { currentWorkspace } = useWorkspace();
  const { createAgent, isCreating, refreshAgents } = useAgents(currentWorkspace?.id ?? null);
  const navigate = useNavigate();

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      if (!currentWorkspace) {
        message.error('请先选择工作空间');
        return;
      }

      const agentData: AgentCreate = {
        name: values.name,
        description: values.description,
        workspace_id: currentWorkspace.id,
        config: {
          name: values.name,
          description: values.description,
          instructions: values.instructions,
          tools: [],
          subagents: [],
        },
      };

      const newAgent = await createAgent(agentData);
      // 等待列表刷新完成后再导航，确保新智能体在列表中并自动选中
      await refreshAgents();
      form.resetFields();
      onCancel();
      onSuccess?.();
      navigate(`/management/agents/${newAgent.id}`);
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
      title="创建智能体"
      open={open}
      onOk={handleSubmit}
      onCancel={onCancel}
      confirmLoading={isCreating}
      okText="创建"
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
