import type { ReactNode } from 'react';
import type { WorkspaceRole } from '../../api/management/types';
import { usePermissions } from '../../hooks/usePermissions';

interface PermissionGuardProps {
  requiredRole: WorkspaceRole;
  workspaceId: number | null;
  children: ReactNode;
  fallback?: ReactNode;
}

export const PermissionGuard = ({
  requiredRole,
  workspaceId,
  children,
  fallback = null,
}: PermissionGuardProps) => {
  const { hasRole, isLoading } = usePermissions(workspaceId);

  if (isLoading) {
    return null;
  }

  if (!hasRole(requiredRole)) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
};




