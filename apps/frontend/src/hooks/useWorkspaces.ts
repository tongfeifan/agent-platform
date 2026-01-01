import { useQueryClient } from '@tanstack/react-query';
import {
  getGetWorkspacesApiManagementWorkspacesGetQueryKey,
  useGetWorkspacesApiManagementWorkspacesGet,
  useCreateWorkspaceApiManagementWorkspacesPost,
  useUpdateWorkspaceApiManagementWorkspacesWorkspaceIdPut,
  useDeleteWorkspaceApiManagementWorkspacesWorkspaceIdDelete,
} from '../api/management/workspaces/workspaces';
import type { WorkspaceCreate, WorkspaceUpdate } from '../api/management/types';
import { createMutationErrorHandler } from '../utils/errorHandler';
import { notifySuccess } from '../utils/notify';

export const useWorkspaces = () => {
  const queryClient = useQueryClient();
  const workspacesQueryKey = getGetWorkspacesApiManagementWorkspacesGetQueryKey();

  const { data: workspaces = [], isLoading, refetch } = useGetWorkspacesApiManagementWorkspacesGet();

  const createMutation = useCreateWorkspaceApiManagementWorkspacesPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: workspacesQueryKey });
        notifySuccess('工作空间创建成功');
      },
      onError: createMutationErrorHandler('创建工作空间失败'),
    },
  });

  const updateMutation = useUpdateWorkspaceApiManagementWorkspacesWorkspaceIdPut({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: workspacesQueryKey });
        notifySuccess('工作空间更新成功');
      },
      onError: createMutationErrorHandler('更新工作空间失败'),
    },
  });

  const deleteMutation = useDeleteWorkspaceApiManagementWorkspacesWorkspaceIdDelete({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({ queryKey: workspacesQueryKey });
        notifySuccess('工作空间删除成功');
      },
      onError: createMutationErrorHandler('删除工作空间失败'),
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
