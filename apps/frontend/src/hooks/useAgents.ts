import { useQueryClient } from '@tanstack/react-query';
import {
  getGetAgentApiManagementAgentsAgentIdGetQueryKey,
  getGetAgentsApiManagementAgentsGetQueryKey,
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
  AgentResponse,
} from '../api/management/types';
import { createMutationErrorHandler } from '../utils/errorHandler';
import { notifySuccess } from '../utils/notify';

export const useAgents = (workspaceId: number | null) => {
  const queryClient = useQueryClient();
  const agentsParams = workspaceId ? { workspace_id: workspaceId } : undefined;
  const agentsQueryKey = getGetAgentsApiManagementAgentsGetQueryKey(agentsParams);

  const { data: agents = [], isLoading, refetch } = useGetAgentsApiManagementAgentsGet(
    agentsParams,
    {
      query: {
        queryKey: agentsQueryKey,
        enabled: !!workspaceId,
      },
    }
  );

  const createMutation = useCreateAgentApiManagementAgentsPost({
    mutation: {
      onSuccess: (data: AgentResponse) => {
        // 立即更新缓存，将新智能体添加到列表中
        queryClient.setQueryData<AgentResponse[]>(
          agentsQueryKey,
          (oldAgents) => {
            if (!oldAgents) return [data];
            return [...oldAgents, data];
          }
        );
        // 同时触发重新获取以确保数据同步
        queryClient.invalidateQueries({ queryKey: agentsQueryKey });
        notifySuccess('智能体创建成功');
      },
      onError: createMutationErrorHandler('创建智能体失败'),
    },
  });

  const updateMutation = useUpdateAgentApiManagementAgentsAgentIdPut({
    mutation: {
      onSuccess: (_data, variables) => {
        queryClient.invalidateQueries({ queryKey: agentsQueryKey });
        queryClient.invalidateQueries({
          queryKey: getGetAgentApiManagementAgentsAgentIdGetQueryKey(variables.agentId),
        });
        notifySuccess('智能体更新成功');
      },
      onError: createMutationErrorHandler('更新智能体失败'),
    },
  });

  const deleteMutation = useDeleteAgentApiManagementAgentsAgentIdDelete({
    mutation: {
      onSuccess: (_data, variables) => {
        queryClient.invalidateQueries({ queryKey: agentsQueryKey });
        queryClient.removeQueries({
          queryKey: getGetAgentApiManagementAgentsAgentIdGetQueryKey(variables.agentId),
        });
        notifySuccess('智能体删除成功');
      },
      onError: createMutationErrorHandler('删除智能体失败'),
    },
  });

  const publishMutation = usePublishAgentApiManagementAgentsAgentIdPublishPost({
    mutation: {
      onSuccess: (_data, variables) => {
        queryClient.invalidateQueries({ queryKey: agentsQueryKey });
        queryClient.invalidateQueries({
          queryKey: getGetAgentApiManagementAgentsAgentIdGetQueryKey(variables.agentId),
        });
        notifySuccess('智能体发布成功');
      },
      onError: createMutationErrorHandler('发布智能体失败'),
    },
  });

  const unpublishMutation = useUnpublishAgentApiManagementAgentsAgentIdUnpublishPost({
    mutation: {
      onSuccess: (_data, variables) => {
        queryClient.invalidateQueries({ queryKey: agentsQueryKey });
        queryClient.invalidateQueries({
          queryKey: getGetAgentApiManagementAgentsAgentIdGetQueryKey(variables.agentId),
        });
        notifySuccess('智能体取消发布成功');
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
        queryKey: getGetAgentApiManagementAgentsAgentIdGetQueryKey(agentId ?? 0),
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
