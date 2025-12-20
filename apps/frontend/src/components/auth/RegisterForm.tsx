import { Form, Input, Button, message } from 'antd';
import { useNavigate } from 'react-router-dom';
import { useRegisterApiManagementUsersRegisterPost } from '../../api/management/users/users';
import { useAuth } from '../../hooks/useAuth';
import type { UserRegister } from '../../api/management/types';
import { handleError } from '../../utils/errorHandler';

export const RegisterForm = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const { mutate: registerMutate, isPending } = useRegisterApiManagementUsersRegisterPost();

  const onFinish = (values: UserRegister & { confirmPassword: string }) => {
    const { confirmPassword, ...registerData } = values;
    registerMutate(
      { data: registerData },
      {
        onSuccess: (user) => {
          message.success('注册成功');
          // 注册成功后需要登录获取 token
          // 这里先跳转到登录页，让用户登录
          // 或者可以自动调用登录 API（如果后端支持）
          navigate('/login', { state: { username: user.username } });
        },
        onError: (error: unknown) => {
          handleError(error, '注册失败，请重试');
        },
      }
    );
  };

  return (
    <Form
      name="register"
      onFinish={onFinish}
      layout="vertical"
      autoComplete="off"
      style={{ maxWidth: 400 }}
    >
      <Form.Item
        label="用户名"
        name="username"
        rules={[
          { required: true, message: '请输入用户名' },
          { min: 3, message: '用户名至少3个字符' },
        ]}
      >
        <Input placeholder="请输入用户名" />
      </Form.Item>

      <Form.Item
        label="邮箱"
        name="email"
        rules={[
          { required: true, message: '请输入邮箱' },
          { type: 'email', message: '请输入有效的邮箱地址' },
        ]}
      >
        <Input placeholder="请输入邮箱" />
      </Form.Item>

      <Form.Item label="全名" name="full_name">
        <Input placeholder="请输入全名（可选）" />
      </Form.Item>

      <Form.Item
        label="密码"
        name="password"
        rules={[
          { required: true, message: '请输入密码' },
          { min: 6, message: '密码至少6个字符' },
        ]}
      >
        <Input.Password placeholder="请输入密码" />
      </Form.Item>

      <Form.Item
        label="确认密码"
        name="confirmPassword"
        dependencies={['password']}
        rules={[
          { required: true, message: '请确认密码' },
          ({ getFieldValue }) => ({
            validator(_, value) {
              if (!value || getFieldValue('password') === value) {
                return Promise.resolve();
              }
              return Promise.reject(new Error('两次输入的密码不一致'));
            },
          }),
        ]}
      >
        <Input.Password placeholder="请再次输入密码" />
      </Form.Item>

      <Form.Item>
        <Button type="primary" htmlType="submit" block loading={isPending}>
          注册
        </Button>
      </Form.Item>
    </Form>
  );
};

