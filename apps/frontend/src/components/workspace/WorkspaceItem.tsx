import { Typography, Space, Button } from 'antd';
import { FolderOutlined, EditOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { usePermissions } from '../../hooks/usePermissions';
import type { WorkspaceResponse } from '../../api/management/types';
import { getGetAgentsApiManagementAgentsGetQueryKey, useGetAgentsApiManagementAgentsGet } from '../../api/management/agents/agents';
import { useState } from 'react';

const { Text } = Typography;

interface WorkspaceItemProps {
  workspace: WorkspaceResponse;
}

export const WorkspaceItem = ({ workspace }: WorkspaceItemProps) => {
  const { currentWorkspace, switchWorkspace } = useWorkspace();
  const navigate = useNavigate();
  const [showEdit, setShowEdit] = useState(false);
  const isActive = currentWorkspace?.id === workspace.id;
  const { hasRole } = usePermissions(workspace.id);
  const isOwner = hasRole('owner');

  const { data: agents = [] } = useGetAgentsApiManagementAgentsGet(
    { workspace_id: workspace.id },
    {
      query: {
        enabled: true,
        queryKey: getGetAgentsApiManagementAgentsGetQueryKey({ workspace_id: workspace.id }),
      },
    }
  );

  const agentCount = agents.length;

  const handleClick = () => {
    switchWorkspace(workspace.id);
  };

  const handleEditClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigate(`/management/workspaces/${workspace.id}/edit`);
  };

  return (
    <div
      onClick={handleClick}
      onMouseEnter={() => setShowEdit(true)}
      onMouseLeave={() => setShowEdit(false)}
      style={{
        padding: '6px 0',
        marginBottom: '3px',
        cursor: 'pointer',
        backgroundColor: isActive ? '#f5f5f5' : 'transparent',
        border: isActive ? '1px solid #e8e8e8' : '1px solid transparent',
        transition: 'all 0.2s',
        position: 'relative',
      }}
    >
      <Space style={{ width: '100%', justifyContent: 'space-between', paddingLeft: 16, paddingRight: 16 }}>
        <Space>
          <FolderOutlined style={{ color: isActive ? '#595959' : '#8c8c8c' }} />
          <div style={{ flex: 1, minWidth: 0 }}>
            <div>
              <Text strong={isActive} style={{ fontSize: 13 }}>
                {workspace.name}
              </Text>
            </div>
            <div>
              <Text type="secondary" style={{ fontSize: 11 }}>
                {agentCount}个智能体
              </Text>
            </div>
          </div>
        </Space>
        {isOwner && showEdit && (
          <Button
            type="text"
            size="small"
            icon={<EditOutlined />}
            onClick={handleEditClick}
            style={{
              padding: '2px 4px',
              minWidth: 'auto',
              height: 'auto',
            }}
          />
        )}
      </Space>
    </div>
  );
};
