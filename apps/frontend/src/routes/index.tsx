import { Suspense, lazy } from 'react';
import { Routes, Route, Navigate, Outlet } from 'react-router-dom';
import { Spin } from 'antd';
import { ProtectedRoute } from '../components/layout/ProtectedRoute';
import { MainLayout } from '../components/layout/MainLayout';

const HomePage = lazy(async () => {
  const mod = await import('../pages/HomePage');
  return { default: mod.HomePage };
});

const LoginPage = lazy(async () => {
  const mod = await import('../pages/auth/LoginPage');
  return { default: mod.LoginPage };
});

const DashboardPage = lazy(async () => {
  const mod = await import('../pages/management/DashboardPage');
  return { default: mod.DashboardPage };
});

const WorkspaceEditPage = lazy(async () => {
  const mod = await import('../pages/management/WorkspaceEditPage');
  return { default: mod.WorkspaceEditPage };
});

const AgentCreatePage = lazy(async () => {
  const mod = await import('../pages/management/AgentCreatePage');
  return { default: mod.AgentCreatePage };
});

const AgentDetailPage = lazy(async () => {
  const mod = await import('../pages/management/AgentDetailPage');
  return { default: mod.AgentDetailPage };
});

const AgentChatPage = lazy(async () => {
  const mod = await import('../pages/chat/AgentChatPage');
  return { default: mod.AgentChatPage };
});

const CreatorProfilePage = lazy(async () => {
  const mod = await import('../pages/creator/CreatorProfilePage');
  return { default: mod.CreatorProfilePage };
});

const RouteFallback = () => (
  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
    <Spin size="large" />
  </div>
);

// 管理板块布局组件
const ManagementLayout = () => {
  return (
    <ProtectedRoute>
      <MainLayout>
        <Outlet />
      </MainLayout>
    </ProtectedRoute>
  );
};

export const AppRoutes = () => {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
        {/* 根路径：首页（公开） */}
        <Route path="/" element={<HomePage />} />
        {/* 创作者主页（公开） */}
        <Route path="/u/:username" element={<CreatorProfilePage />} />

        {/* 认证路由 */}
        <Route path="/login" element={<LoginPage />} />
        {/* 不再提供独立注册页：统一到登录页（登录即注册） */}
        <Route path="/register" element={<Navigate to="/login" replace />} />

        {/* 管理板块路由（需要认证） */}
        <Route path="/management" element={<ManagementLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="workspaces/:id/edit" element={<WorkspaceEditPage />} />
          <Route path="agents/new" element={<AgentCreatePage />} />
          <Route path="agents/:id" element={<AgentDetailPage />} />
        </Route>

        {/* 对话页面 */}
        <Route
          path="/agents/:id/chat"
          element={
            <ProtectedRoute>
              <AgentChatPage />
            </ProtectedRoute>
          }
        />

        {/* 404 重定向到首页 */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
};
