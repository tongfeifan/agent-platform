import { Modal } from 'antd';
import { ExclamationCircleFilled } from '@ant-design/icons';
import { useAgents } from '../../hooks/useAgents';
import { useNavigate } from 'react-router-dom';
import type { AgentResponse } from '../../api/management/types';

interface UseAgentDeleteConfirmProps {
  agent: AgentResponse | null;
  onDeleted?: () => void;
}

export const useAgentDeleteConfirm = ({ agent, onDeleted }: UseAgentDeleteConfirmProps) => {
  const { deleteAgent, isDeleting } = useAgents(agent?.workspace_id ?? null);
  const navigate = useNavigate();

  const handleDelete = () => {
    if (!agent) return;

    Modal.confirm({
      title: '确认删除智能体',
      icon: <ExclamationCircleFilled />,
      content: `确定要删除智能体 "${agent.name}" 吗？此操作不可恢复。`,
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
	      onOk: async () => {
	        try {
	          await deleteAgent(agent.id);
	          onDeleted?.();
	          navigate('/management');
	        } catch {
	          // Error is handled by useAgents hook
	        }
	      },
	    });
	  };

  return { handleDelete, isDeleting };
};
