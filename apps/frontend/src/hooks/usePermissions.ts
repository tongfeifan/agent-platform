import { useMemo } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useGetWorkspaceMembersApiWorkspacesWorkspaceIdMembersGet } from '../api/management/permissions/permissions';
import type { WorkspaceRole } from '../api/management/types';

const ROLE_HIERARCHY: Record<WorkspaceRole, number> = {
  owner: 3,
  developer: 2,
  viewer: 1,
};

export const usePermissions = (workspaceId: number | null) => {
  const { user } = useAuth();

  const { data: members = [], isLoading } = useGetWorkspaceMembersApiWorkspacesWorkspaceIdMembersGet(
    workspaceId ?? 0,
    {
      query: {
        enabled: !!workspaceId && !!user,
      },
    }
  );

  const currentUserRole = useMemo(() => {
    if (!user || !workspaceId) return null;
    const member = members.find((m) => m.user_id === user.id);
    return member?.role ?? null;
  }, [members, user, workspaceId]);

  const hasRole = (requiredRole: WorkspaceRole): boolean => {
    if (!currentUserRole) return false;
    const userLevel = ROLE_HIERARCHY[currentUserRole];
    const requiredLevel = ROLE_HIERARCHY[requiredRole];
    return userLevel >= requiredLevel;
  };

  const canEdit = useMemo(() => hasRole('developer'), [currentUserRole, members]);
  const canDelete = useMemo(() => hasRole('owner'), [currentUserRole, members]);
  const canPublish = useMemo(() => hasRole('developer'), [currentUserRole, members]);

  return {
    currentUserRole,
    isLoading,
    hasRole,
    canEdit,
    canDelete,
    canPublish,
  };
};

