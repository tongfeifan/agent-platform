import { Empty } from 'antd';
import { WorkspaceItem } from './WorkspaceItem';
import type { WorkspaceResponse } from '../../api/management/types';

interface WorkspaceListProps {
  workspaces: WorkspaceResponse[];
}

export const WorkspaceList = ({ workspaces }: WorkspaceListProps) => {
  if (workspaces.length === 0) {
    return (
      <div style={{ padding: '12px 16px', textAlign: 'center' }}>
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description={<span style={{ fontSize: 12 }}>暂无工作空间</span>}
        />
      </div>
    );
  }

  return (
    <div>
      {workspaces.map((workspace) => (
        <WorkspaceItem key={workspace.id} workspace={workspace} />
      ))}
    </div>
  );
};

