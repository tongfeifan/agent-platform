import { useQueryClient } from '@tanstack/react-query';
import {
  useGetAgentsApiManagementAgentsGet,
  useGetAgentApiManagementAgentsAgentIdGet,
  useCreateAgentApiManagementAgentsPost,
  useUpdateAgentApiManagementAgentsAgentIdPut,
  useDeleteAgentApiManagementAgentsAgentIdDelete,
  usePublishAgentApiManagementAgentsAgentIdPublishPost,
  useUnpublishAgentApiManagementAgentsAgentIdUnpublishPost,
} from '../api/management/agents/agents';
import type {
  AgentCreate,
  AgentUpdate,
  AgentPublish,
} from '../api/management/types';
import { message } from 'antd';
import { createMutationErrorHandler, isPermissionError, extractErrorMessage } from '../utils/errorHandler';
import { QUERY_KEYS } from '../constants';

export const useAgents = (workspaceId: number | null) => {
  const queryClient = useQueryClient();

  const { data: agents = [], isLoading, refetch } = useGetAgentsApiManagementAgentsGet(
    workspaceId ? { workspace_id: workspaceId } : undefined,
    {
      query: {
        enabled: !!workspaceId,
      },
    }
  );

  const createMutation = useCreateAgentApiManagementAgentsPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.agents });
        message.success('智能体创建成功');
      },
      onError: createMutationErrorHandler('创建智能体失败'),
    },
  });

  const updateMutation = useUpdateAgentApiManagementAgentsAgentIdPut({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.agents });
        message.success('智能体更新成功');
      },
      onError: createMutationErrorHandler('更新智能体失败'),
    },
  });

  const deleteMutation = useDeleteAgentApiManagementAgentsAgentIdDelete({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.agents });
        message.success('智能体删除成功');
      },
      onError: createMutationErrorHandler('删除智能体失败'),
    },
  });

  const publishMutation = usePublishAgentApiManagementAgentsAgentIdPublishPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.agents });
        message.success('智能体发布成功');
      },
      onError: createMutationErrorHandler('发布智能体失败'),
    },
  });

  const unpublishMutation = useUnpublishAgentApiManagementAgentsAgentIdUnpublishPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.agents });
        message.success('智能体取消发布成功');
      },
      onError: createMutationErrorHandler('取消发布智能体失败'),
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
  const { data: agent, isLoading, refetch } = useGetAgentApiManagementAgentsAgentIdGet(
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

