import { Typography, Collapse, Button } from 'antd';
import { PlusOutlined, DownOutlined } from '@ant-design/icons';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import { useAgents } from '../../hooks/useAgents';
import { usePermissions } from '../../hooks/usePermissions';
import { PermissionGuard } from '../permissions/PermissionGuard';
import { AgentSearchInput } from './AgentSearchInput';
import { AgentsList } from './AgentsList';

const { Text } = Typography;
const { Panel } = Collapse;

export const AgentsSection = () => {
  const navigate = useNavigate();
  const { currentWorkspace } = useWorkspace();
  const { agents, isLoading } = useAgents(currentWorkspace?.id ?? null);
  const { canEdit } = usePermissions(currentWorkspace?.id ?? null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isExpanded, setIsExpanded] = useState(true);

  const handleChange = (keys: string | string[]) => {
    setIsExpanded(Array.isArray(keys) && keys.includes('1'));
  };

  if (!currentWorkspace) {
    return (
      <div
        style={{
          padding: '12px 16px',
        }}
      >
        <Text type="secondary" style={{ fontSize: 12 }}>
          请先选择工作空间
        </Text>
      </div>
    );
  }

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
                  <Text strong>Agents</Text>
                ) : (
                  <Text strong style={{ fontSize: 14 }}>
                    {agents.length}个智能体
                  </Text>
                )}
                <DownOutlined
                  rotate={isExpanded ? 0 : 180}
                  style={{ fontSize: 10, color: '#8c8c8c' }}
                />
              </div>
              {isExpanded && (
                <PermissionGuard
                  requiredRole="developer"
                  workspaceId={currentWorkspace?.id ?? null}
                >
                  <Button
                    type="text"
                    size="small"
                    icon={<PlusOutlined />}
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate('/management/agents/new');
                    }}
                    disabled={!canEdit}
                    style={{ padding: 0, minWidth: 'auto' }}
                  />
                </PermissionGuard>
              )}
            </div>
          }
          key="1"
          style={{ padding: 0 }}
        >
          <div style={{ marginTop: 6 }}>
            <div style={{ paddingLeft: 16, paddingRight: 16, marginBottom: 8 }}>
              <AgentSearchInput value={searchQuery} onChange={setSearchQuery} />
            </div>
            {isLoading ? (
              <div style={{ paddingLeft: 16, paddingRight: 16 }}>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  加载中...
                </Text>
              </div>
            ) : (
              <>
                <AgentsList agents={agents} searchQuery={searchQuery} />
              </>
            )}
          </div>
        </Panel>
      </Collapse>
    </div>
  );
};
