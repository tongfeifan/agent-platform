import { useMemo, useCallback } from 'react';
import { useAuth } from '../contexts/authContextStore';
import {
  getGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGetQueryKey,
  useGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGet,
} from '../api/management/permissions/permissions';
import type { WorkspaceRole } from '../api/management/types';
import { ROLE_HIERARCHY } from '../constants';

export const usePermissions = (workspaceId: number | null) => {
  const { user } = useAuth();

  const { data: members = [], isLoading } = useGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGet(
    workspaceId ?? 0,
    {
      query: {
        queryKey: getGetWorkspaceMembersApiManagementWorkspacesWorkspaceIdMembersGetQueryKey(workspaceId ?? 0),
        enabled: !!workspaceId && !!user,
      },
    }
  );

  const currentUserRole = useMemo(() => {
    if (!user || !workspaceId) return null;
    const member = members.find((m) => m.user_id === user.id);
    return member?.role ?? null;
  }, [members, user, workspaceId]);

  const hasRole = useCallback(
    (requiredRole: WorkspaceRole): boolean => {
      if (!currentUserRole) return false;
      const userLevel = ROLE_HIERARCHY[currentUserRole];
      const requiredLevel = ROLE_HIERARCHY[requiredRole];
      return userLevel >= requiredLevel;
    },
    [currentUserRole]
  );

  const canEdit = useMemo(() => hasRole('developer'), [hasRole]);
  const canDelete = useMemo(() => hasRole('owner'), [hasRole]);
  const canPublish = useMemo(() => hasRole('developer'), [hasRole]);

  return {
    currentUserRole,
    isLoading,
    hasRole,
    canEdit,
    canDelete,
    canPublish,
  };
};
