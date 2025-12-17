import type { WorkspaceRole, AgentStatus } from '../api/management/types';

/**
 * 角色层级配置
 */
export const ROLE_HIERARCHY: Record<WorkspaceRole, number> = {
  owner: 3,
  developer: 2,
  viewer: 1,
};

/**
 * 角色显示配置
 */
export const ROLE_CONFIG: Record<WorkspaceRole, { color: string; text: string }> = {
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

/**
 * 智能体状态配置
 */
export const AGENT_STATUS_CONFIG: Record<AgentStatus, { color: string; text: string }> = {
  draft: {
    color: 'default',
    text: '草稿',
  },
  published: {
    color: 'green',
    text: '已发布',
  },
  archived: {
    color: 'orange',
    text: '已归档',
  },
};

/**
 * React Query 查询键常量
 */
export const QUERY_KEYS = {
  agents: ['/api/agents/'] as const,
  agent: (id: number) => ['/api/agents', id] as const,
  workspaces: ['/api/workspaces/'] as const,
  workspace: (id: number) => ['/api/workspaces', id] as const,
  workspaceMembers: (workspaceId: number) => ['/api/workspaces', workspaceId, 'members'] as const,
  currentUser: ['/api/users/me'] as const,
} as const;

