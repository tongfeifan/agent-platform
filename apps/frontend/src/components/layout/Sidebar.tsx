import { Layout, Typography, Button, Dropdown, Avatar, Space, FloatButton } from 'antd';
import { HomeOutlined, MenuFoldOutlined, MenuUnfoldOutlined } from '@ant-design/icons';
import { useAuth } from '../../hooks/useAuth';
import { useNavigate } from 'react-router-dom';
import type { MenuProps } from 'antd';
import { WorkspaceSection } from '../workspace/WorkspaceSection';
import { AgentsSection } from '../sidebar/AgentsSection';
import { useSidebar } from './sidebarContext';

const { Sider } = Layout;
const { Text } = Typography;

export const Sidebar = () => {
  const { collapsed, setCollapsed } = useSidebar();
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleGoToProfile = () => {
    if (!user?.username) return;
    navigate(`/u/${encodeURIComponent(user.username)}`);
  };

  const userMenuItems: MenuProps['items'] = [
    {
      key: 'profile',
      label: '个人主页',
      icon: <HomeOutlined />,
      disabled: !user?.username,
      onClick: handleGoToProfile,
    },
    {
      type: 'divider',
    },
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
    <>
      <Sider
        width={collapsed ? 0 : 200}
        style={{
          background: '#fafafa',
          borderRight: collapsed ? 'none' : '1px solid #e8e8e8',
          height: '100vh',
          position: 'fixed',
          left: 0,
          top: 0,
          overflow: collapsed ? 'hidden' : 'auto',
          transition: 'width 0.2s, border 0.2s',
          zIndex: 100,
        }}
      >
        {/* Logo 区域 */}
        <div
          style={{
            padding: '12px 16px',
          }}
        >
          {!collapsed && (
            <Text 
              strong 
              style={{ 
                fontSize: 18, 
                cursor: 'pointer',
                display: 'block',
                transition: 'color 0.2s'
              }}
              onClick={() => navigate('/')}
              onMouseEnter={(e) => {
                e.currentTarget.style.color = '#1890ff';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = 'inherit';
              }}
            >
              墨鱼搭
            </Text>
          )}
        </div>

        {/* Projects 区域 */}
        {!collapsed && <WorkspaceSection />}

        {/* Agents 区域 */}
        {!collapsed && <AgentsSection />}

        {/* 展开/折叠按钮（左下角，用户信息区域上方，靠右） */}
        {!collapsed && (
          <div
            style={{
              position: 'absolute',
              bottom: 95,
              left: 0,
              right: 0,
              padding: '0 16px',
              display: 'flex',
              justifyContent: 'flex-end',
            }}
          >
            <Button
              type="text"
              icon={<MenuFoldOutlined style={{ fontSize: 12 }} />}
              onClick={() => setCollapsed(true)}
              style={{
                padding: '4px 8px',
                fontSize: 12,
              }}
            />
          </div>
        )}

        {/* 用户信息区域（底部） */}
        {!collapsed && (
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
            <Dropdown menu={{ items: userMenuItems }} placement="topLeft" trigger={['click']}>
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
                  <Avatar style={{ background: '#1890ff' }} size="small" src={user?.avatar_url}>
                    {user?.nick_name?.[0]?.toUpperCase() || user?.username?.[0]?.toUpperCase() || 'U'}
                  </Avatar>
                  <div>
                    <div>
                      <Text strong style={{ fontSize: 13 }}>
                        {user?.nick_name || user?.username || '用户'}
                      </Text>
                    </div>
                    <div>
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        {user?.username ? `@${user.username}` : ''}
                      </Text>
                    </div>
                  </div>
                </Space>
              </div>
            </Dropdown>
          </div>
        )}
      </Sider>
      {/* 收起时显示悬浮按钮 */}
      {collapsed && (
        <FloatButton
          icon={<MenuUnfoldOutlined style={{ fontSize: 15 }} />}
          type="default"
          style={{
            left: 4,
            bottom: 12,
            zIndex: 101,
            width: 24,
            height: 24,
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.15)',
          }}
          onClick={() => setCollapsed(false)}
        />
      )}
    </>
  );
};
