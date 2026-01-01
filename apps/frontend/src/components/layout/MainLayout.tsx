import { Layout } from 'antd';
import { useState } from 'react';
import { Sidebar } from './Sidebar';
import { SidebarContext } from './sidebarContext';

const { Content } = Layout;

interface MainLayoutProps {
  children: React.ReactNode;
}

export const MainLayout = ({ children }: MainLayoutProps) => {
  const [collapsed, setCollapsed] = useState(false);
  
  return (
    <SidebarContext.Provider value={{ collapsed, setCollapsed }}>
      <Layout style={{ minHeight: '100vh' }}>
        <Sidebar />
        <Layout>
          <Content
            style={{
              marginLeft: collapsed ? 0 : 200,
              padding: 0,
              background: '#ffffff',
              overflow: 'auto',
              minHeight: '100vh',
              height: '100vh',
              display: 'flex',
              flexDirection: 'column',
              transition: 'margin-left 0.2s',
            }}
          >
            {children}
          </Content>
        </Layout>
      </Layout>
    </SidebarContext.Provider>
  );
};
