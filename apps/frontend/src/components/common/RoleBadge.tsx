import { Tag } from 'antd';
import type { WorkspaceRole } from '../../api/management/types';
import { ROLE_CONFIG } from '../../constants';

interface RoleBadgeProps {
  role: WorkspaceRole;
}

export const RoleBadge = ({ role }: RoleBadgeProps) => {
  const config = ROLE_CONFIG[role];

  return <Tag color={config.color}>{config.text}</Tag>;
};

