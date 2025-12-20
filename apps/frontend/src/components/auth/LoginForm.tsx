import { Form, Input, Button, message } from 'antd';
import { useNavigate } from 'react-router-dom';
import { useLoginApiManagementUsersLoginPost } from '../../api/management/users/users';
import { useAuth } from '../../hooks/useAuth';
import type { UserLogin } from '../../api/management/types';
import { handleError } from '../../utils/errorHandler';

export const LoginForm = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const { mutate: loginMutate, isPending } = useLoginApiManagementUsersLoginPost();

  const onFinish = (values: UserLogin) => {
    loginMutate(
      { data: values },
      {
        onSuccess: (response) => {
          // 登录成功后，设置 token，AuthContext 会自动获取用户信息
          if (response.access_token) {
            login(response.access_token);
            message.success('登录成功');
            navigate('/management');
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

