import { useQueryClient } from '@tanstack/react-query';
import {
  useGetAgentsApiAgentsGet,
  useGetAgentApiAgentsAgentIdGet,
  useCreateAgentApiAgentsPost,
  useUpdateAgentApiAgentsAgentIdPut,
  useDeleteAgentApiAgentsAgentIdDelete,
  usePublishAgentApiAgentsAgentIdPublishPost,
  useUnpublishAgentApiAgentsAgentIdUnpublishPost,
} from '../api/management/agents/agents';
import type {
  AgentCreate,
  AgentUpdate,
  AgentPublish,
} from '../api/management/types';
import { message } from 'antd';

export const useAgents = (workspaceId: number | null) => {
  const queryClient = useQueryClient();

  const { data: agents = [], isLoading, refetch } = useGetAgentsApiAgentsGet(
    workspaceId ? { workspace_id: workspaceId } : undefined,
    {
      query: {
        enabled: !!workspaceId,
      },
    }
  );

  const createMutation = useCreateAgentApiAgentsPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/agents/'] });
        message.success('智能体创建成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '创建智能体失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  const updateMutation = useUpdateAgentApiAgentsAgentIdPut({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/agents/'] });
        queryClient.invalidateQueries({ queryKey: ['/api/agents'] });
        message.success('智能体更新成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '更新智能体失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  const deleteMutation = useDeleteAgentApiAgentsAgentIdDelete({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/agents/'] });
        message.success('智能体删除成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '删除智能体失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  const publishMutation = usePublishAgentApiAgentsAgentIdPublishPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/agents/'] });
        queryClient.invalidateQueries({ queryKey: ['/api/agents'] });
        message.success('智能体发布成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '发布智能体失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  const unpublishMutation = useUnpublishAgentApiAgentsAgentIdUnpublishPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/agents/'] });
        queryClient.invalidateQueries({ queryKey: ['/api/agents'] });
        message.success('智能体取消发布成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '取消发布智能体失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  return {
    agents,
    isLoading,
    refreshAgents: refetch,
    createAgent: (data: AgentCreate) => {
      return createMutation.mutateAsync({ data });
    },
    updateAgent: (agentId: number, data: AgentUpdate) => {
      return updateMutation.mutateAsync({ agentId, data });
    },
    deleteAgent: (agentId: number) => {
      return deleteMutation.mutateAsync({ agentId });
    },
    publishAgent: (agentId: number, data: AgentPublish) => {
      return publishMutation.mutateAsync({ agentId, data });
    },
    unpublishAgent: (agentId: number) => {
      return unpublishMutation.mutateAsync({ agentId });
    },
    isCreating: createMutation.isPending,
    isUpdating: updateMutation.isPending,
    isDeleting: deleteMutation.isPending,
    isPublishing: publishMutation.isPending,
    isUnpublishing: unpublishMutation.isPending,
  };
};

export const useAgent = (agentId: number | null) => {
  const { data: agent, isLoading, refetch } = useGetAgentApiAgentsAgentIdGet(
    agentId ?? 0,
    {
      query: {
        enabled: !!agentId,
      },
    }
  );

  return {
    agent,
    isLoading,
    refreshAgent: refetch,
  };
};

