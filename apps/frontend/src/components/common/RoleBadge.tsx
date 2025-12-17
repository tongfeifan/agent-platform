import { Tag } from 'antd';
import type { WorkspaceRole } from '../../api/management/types';

interface RoleBadgeProps {
  role: WorkspaceRole;
}

const ROLE_CONFIG: Record<WorkspaceRole, { color: string; text: string }> = {
  owner: {
    color: 'gold',
    text: 'OWNER',
  },
  developer: {
    color: 'blue',
    text: 'DEVELOPER',
  },
  viewer: {
    color: 'default',
    text: 'VIEWER',
  },
};

export const RoleBadge = ({ role }: RoleBadgeProps) => {
  const config = ROLE_CONFIG[role];

  return <Tag color={config.color}>{config.text}</Tag>;
};

