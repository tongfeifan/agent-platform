import { useQueryClient } from '@tanstack/react-query';
import {
  getGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGetQueryKey,
  useGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGet,
  useGrantPermissionApiManagementWorkspacesWorkspaceIdMembersPost,
  useUpdatePermissionApiManagementWorkspacesWorkspaceIdMembersUserIdPut,
  useRevokePermissionApiManagementWorkspacesWorkspaceIdMembersUserIdDelete,
} from '../api/management/permissions/permissions';
import type {
  WorkspaceMemberCreate,
  WorkspaceMemberUpdate,
} from '../api/management/types';
import { createMutationErrorHandler } from '../utils/errorHandler';
import { notifySuccess } from '../utils/notify';

export const useWorkspaceMembers = (workspaceId: number | null) => {
  const queryClient = useQueryClient();
  const membersQueryKey = getGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGetQueryKey(
    workspaceId ?? 0
  );

  const {
    data: members = [],
    isLoading,
    refetch,
  } = useGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGet(
    workspaceId ?? 0,
    {
      query: {
        queryKey: membersQueryKey,
        enabled: !!workspaceId,
      },
    }
  );

  const grantMutation = useGrantPermissionApiManagementWorkspacesWorkspaceIdMembersPost({
    mutation: {
      onSuccess: () => {
        queryClient.invalidateQueries({
          queryKey: membersQueryKey,
        });
        notifySuccess('成员添加成功');
      },
      onError: createMutationErrorHandler('添加成员失败'),
    },
  });

  const updateMutation =
    useUpdatePermissionApiManagementWorkspacesWorkspaceIdMembersUserIdPut({
      mutation: {
        onSuccess: () => {
          queryClient.invalidateQueries({
            queryKey: membersQueryKey,
          });
          notifySuccess('成员角色更新成功');
        },
        onError: createMutationErrorHandler('更新成员角色失败'),
      },
    });

  const revokeMutation =
    useRevokePermissionApiManagementWorkspacesWorkspaceIdMembersUserIdDelete({
      mutation: {
        onSuccess: () => {
          queryClient.invalidateQueries({
            queryKey: membersQueryKey,
          });
          notifySuccess('成员移除成功');
        },
        onError: createMutationErrorHandler('移除成员失败'),
      },
    });

  return {
    members,
    isLoading,
    refreshMembers: refetch,
    addMember: (data: WorkspaceMemberCreate) => {
      if (!workspaceId) {
        throw new Error('Workspace ID is required');
      }
      return grantMutation.mutateAsync({ workspaceId, data });
    },
    updateMemberRole: (userId: number, data: WorkspaceMemberUpdate) => {
      if (!workspaceId) {
        throw new Error('Workspace ID is required');
      }
      return updateMutation.mutateAsync({ workspaceId, userId, data });
    },
    removeMember: (userId: number) => {
      if (!workspaceId) {
        throw new Error('Workspace ID is required');
      }
      return revokeMutation.mutateAsync({ workspaceId, userId });
    },
    isAdding: grantMutation.isPending,
    isUpdating: updateMutation.isPending,
    isRemoving: revokeMutation.isPending,
  };
};
