import { Layout, Typography, Button, Dropdown, Avatar, Space, Divider } from 'antd';
import { useAuth } from '../../hooks/useAuth';
import { useNavigate } from 'react-router-dom';
import type { MenuProps } from 'antd';
import { WorkspaceSection } from '../workspace/WorkspaceSection';
import { AgentsSection } from '../sidebar/AgentsSection';

const { Sider } = Layout;
const { Text } = Typography;

export const Sidebar = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const userMenuItems: MenuProps['items'] = [
    {
      key: 'settings',
      label: '个人设置',
      disabled: true, // 暂时禁用
    },
    {
      type: 'divider',
    },
    {
      key: 'logout',
      label: '退出登录',
      onClick: handleLogout,
    },
  ];

  return (
    <Sider
      width={200}
      style={{
        background: '#fafafa',
        borderRight: '1px solid #e8e8e8',
        height: '100vh',
        position: 'fixed',
        left: 0,
        top: 0,
        overflow: 'auto',
      }}
    >
      {/* Logo 区域 */}
      <div
        style={{
          padding: '12px 16px',
        }}
      >
        <Text strong style={{ fontSize: 18 }}>
          Agent Platform
        </Text>
      </div>

      {/* Projects 区域 */}
      <WorkspaceSection />

      {/* Agents 区域 */}
      <AgentsSection />

      {/* 用户信息区域（底部） */}
      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          padding: '12px 16px',
          borderTop: '1px solid #e8e8e8',
          background: '#fafafa',
        }}
      >
        <Dropdown menu={{ items: userMenuItems }} placement="topLeft">
          <div
            style={{
              cursor: 'pointer',
              padding: '8px',
              borderRadius: '4px',
              transition: 'background 0.2s',
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = '#f0f0f0';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
            }}
          >
            <Space size="small">
              <Avatar style={{ background: '#1890ff' }} size="small">
                {user?.username?.[0]?.toUpperCase() || 'U'}
              </Avatar>
              <div>
                <div>
                  <Text strong style={{ fontSize: 13 }}>
                    {user?.username || '用户'}
                  </Text>
                </div>
                <div>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    {user?.email || ''}
                  </Text>
                </div>
              </div>
            </Space>
          </div>
        </Dropdown>
      </div>
    </Sider>
  );
};

