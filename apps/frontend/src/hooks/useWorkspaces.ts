import { useQueryClient } from '@tanstack/react-query';
import {
  useGetWorkspacesApiWorkspacesGet,
  useCreateWorkspaceApiWorkspacesPost,
  useUpdateWorkspaceApiWorkspacesWorkspaceIdPut,
  useDeleteWorkspaceApiWorkspacesWorkspaceIdDelete,
} from '../api/management/workspaces/workspaces';
import type { WorkspaceCreate, WorkspaceUpdate } from '../api/management/types';
import { message } from 'antd';

export const useWorkspaces = () => {
  const queryClient = useQueryClient();

  const { data: workspaces = [], isLoading, refetch } = useGetWorkspacesApiWorkspacesGet();

  const createMutation = useCreateWorkspaceApiWorkspacesPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/workspaces/'] });
        message.success('工作空间创建成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '创建工作空间失败';
        message.error(errorMessage);
      },
    },
  });

  const updateMutation = useUpdateWorkspaceApiWorkspacesWorkspaceIdPut({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/workspaces/'] });
        message.success('工作空间更新成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '更新工作空间失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  const deleteMutation = useDeleteWorkspaceApiWorkspacesWorkspaceIdDelete({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: ['/api/workspaces/'] });
        message.success('工作空间删除成功');
      },
      onError: (error: any) => {
        const errorMessage =
          error?.response?.data?.detail || error?.message || '删除工作空间失败';
        if (error?.response?.status === 403) {
          message.error('您没有权限执行此操作');
        } else {
          message.error(errorMessage);
        }
      },
    },
  });

  return {
    workspaces,
    isLoading,
    refreshWorkspaces: refetch,
    createWorkspace: (data: WorkspaceCreate) => {
      return createMutation.mutateAsync({ data });
    },
    updateWorkspace: (workspaceId: number, data: WorkspaceUpdate) => {
      return updateMutation.mutateAsync({ workspaceId, data });
    },
    deleteWorkspace: (workspaceId: number) => {
      return deleteMutation.mutateAsync({ workspaceId });
    },
    isCreating: createMutation.isPending,
    isUpdating: updateMutation.isPending,
    isDeleting: deleteMutation.isPending,
  };
};

