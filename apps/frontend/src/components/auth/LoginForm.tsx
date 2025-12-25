import { Form, Input, Button, message } from 'antd';
import { useNavigate } from 'react-router-dom';
import { useEffect, useRef } from 'react';
import { useLoginApiManagementUsersLoginPost } from '../../api/management/users/users';
import { useAuth } from '../../hooks/useAuth';
import type { UserLogin } from '../../api/management/types';
import { handleError } from '../../utils/errorHandler';

export const LoginForm = () => {
  const navigate = useNavigate();
  const { login, isAuthenticated, isLoading } = useAuth();
  const { mutate: loginMutate, isPending } = useLoginApiManagementUsersLoginPost();
  const loginSuccessRef = useRef(false);

  // 监听认证状态，登录成功后等待用户信息加载完成再跳转
  useEffect(() => {
    if (loginSuccessRef.current && isAuthenticated && !isLoading) {
      navigate('/management');
      loginSuccessRef.current = false;
    }
  }, [isAuthenticated, isLoading, navigate]);

  const onFinish = (values: UserLogin) => {
    loginMutate(
      { data: values },
      {
        onSuccess: (response) => {
          // 登录成功后，设置 token，AuthContext 会自动获取用户信息
          if (response.access_token) {
            login(response.access_token);
            message.success('登录成功');
            loginSuccessRef.current = true;
            // 检查是否已经认证（虽然不太可能，因为 login 会清除 user）
            // 主要依赖 useEffect 监听 isAuthenticated 变化后跳转
          }
        },
        onError: (error: unknown) => {
          handleError(error, '登录失败，请检查用户名和密码');
        },
      }
    );
  };

  return (
    <Form
      name="login"
      onFinish={onFinish}
      layout="vertical"
      autoComplete="off"
      style={{ maxWidth: 400 }}
    >
      <Form.Item
        label="用户名"
        name="username"
        rules={[{ required: true, message: '请输入用户名' }]}
      >
        <Input placeholder="请输入用户名" />
      </Form.Item>

      <Form.Item
        label="密码"
        name="password"
        rules={[{ required: true, message: '请输入密码' }]}
      >
        <Input.Password placeholder="请输入密码" />
      </Form.Item>

      <Form.Item>
        <Button type="primary" htmlType="submit" block loading={isPending}>
          登录
        </Button>
      </Form.Item>
    </Form>
  );
};

