import { Routes, Route, Navigate, Outlet } from 'react-router-dom';
import { LoginPage } from '../pages/auth/LoginPage';
import { RegisterPage } from '../pages/auth/RegisterPage';
import { HomePage } from '../pages/HomePage';
import { DashboardPage } from '../pages/management/DashboardPage';
import { WorkspaceEditPage } from '../pages/management/WorkspaceEditPage';
import { AgentDetailPage } from '../pages/management/AgentDetailPage';
import { AgentCreatePage } from '../pages/management/AgentCreatePage';
import { AgentChatPage } from '../pages/chat/AgentChatPage';
import { ProtectedRoute } from '../components/layout/ProtectedRoute';
import { MainLayout } from '../components/layout/MainLayout';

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
    <Routes>
      {/* 根路径：首页（公开） */}
      <Route path="/" element={<HomePage />} />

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

      {/* 对话页面 */}
      <Route path="/agents/:id/chat" element={
        <ProtectedRoute>
          <AgentChatPage />
        </ProtectedRoute>
      } />

      {/* 404 重定向到首页 */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

