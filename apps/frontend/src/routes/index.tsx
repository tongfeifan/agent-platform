import { Routes, Route, Navigate, Outlet } from 'react-router-dom';
import { LoginPage } from '../pages/auth/LoginPage';
import { RegisterPage } from '../pages/auth/RegisterPage';
import { DashboardPage } from '../pages/management/DashboardPage';
import { WorkspaceEditPage } from '../pages/management/WorkspaceEditPage';
import { AgentDetailPage } from '../pages/management/AgentDetailPage';
import { AgentCreatePage } from '../pages/management/AgentCreatePage';
import { ProtectedRoute } from '../components/layout/ProtectedRoute';
import { MainLayout } from '../components/layout/MainLayout';
import { useAuth } from '../hooks/useAuth';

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
  const { isAuthenticated } = useAuth();

  return (
    <Routes>
      {/* 根路径：根据登录状态重定向 */}
      <Route
        path="/"
        element={
          isAuthenticated ? (
            <Navigate to="/management" replace />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />

      {/* 认证路由 */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* 管理板块路由（需要认证） */}
      <Route path="/management" element={<ManagementLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="workspaces/:id/edit" element={<WorkspaceEditPage />} />
        <Route path="agents/new" element={<AgentCreatePage />} />
        <Route path="agents/:id" element={<AgentDetailPage />} />
      </Route>

      {/* 404 重定向到首页 */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

