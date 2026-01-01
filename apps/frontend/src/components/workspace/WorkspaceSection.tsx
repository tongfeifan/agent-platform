import { Typography, Button, Collapse, Space } from 'antd';
import { PlusOutlined, FolderOutlined, DownOutlined } from '@ant-design/icons';
import { useState } from 'react';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { WorkspaceList } from './WorkspaceList';
import { WorkspaceCreateModal } from './WorkspaceCreateModal';

const { Text } = Typography;
const { Panel } = Collapse;

export const WorkspaceSection = () => {
  const { workspaces, currentWorkspace, refreshWorkspaces, isLoading } = useWorkspace();
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);

  const handleCreateSuccess = () => {
    refreshWorkspaces();
  };

  const handleChange = (keys: string | string[]) => {
    setIsExpanded(Array.isArray(keys) && keys.includes('1'));
  };

  return (
    <div
      style={{
        paddingTop: 12,
        paddingBottom: 12,
      }}
    >
      <Collapse
        className="sidebar-collapse"
        activeKey={isExpanded ? ['1'] : []}
        ghost
        style={{ background: 'transparent' }}
        expandIcon={() => null}
        onChange={handleChange}
      >
        <Panel
          header={
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                width: '100%',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                {isExpanded ? (
                  <Text strong>Workspace</Text>
                ) : (
                  <Space size="small" style={{ flex: 1, minWidth: 0 }}>
                    <FolderOutlined style={{ color: '#1890ff', fontSize: 14 }} />
                    <Text
                      strong
                      ellipsis
                      style={{ fontSize: 14, maxWidth: '120px' }}
                    >
                      {currentWorkspace?.name || '未选择'}
                    </Text>
                  </Space>
                )}
                <DownOutlined
                  rotate={isExpanded ? 0 : 180}
                  style={{ fontSize: 10, color: '#8c8c8c' }}
                />
              </div>
              {isExpanded && (
                <Button
                  type="text"
                  size="small"
                  icon={<PlusOutlined />}
                  onClick={(e) => {
                    e.stopPropagation();
                    setCreateModalOpen(true);
                  }}
                  style={{ padding: 0, minWidth: 'auto' }}
                />
              )}
            </div>
          }
          key="1"
          style={{ padding: 0 }}
        >
          <div style={{ marginTop: 6 }}>
            {isLoading ? (
              <div style={{ paddingLeft: 16, paddingRight: 16 }}>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  加载中...
                </Text>
              </div>
            ) : (
              <WorkspaceList workspaces={workspaces} />
            )}
          </div>
        </Panel>
      </Collapse>

      <WorkspaceCreateModal
        open={createModalOpen}
        onCancel={() => setCreateModalOpen(false)}
        onSuccess={handleCreateSuccess}
      />
    </div>
  );
};
