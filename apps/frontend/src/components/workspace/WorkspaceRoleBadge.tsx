import { RoleBadge } from '../common/RoleBadge';
import type { WorkspaceRole } from '../../api/management/types';

interface WorkspaceRoleBadgeProps {
  role: WorkspaceRole;
}

export const WorkspaceRoleBadge = ({ role }: WorkspaceRoleBadgeProps) => {
  return <RoleBadge role={role} />;
};

