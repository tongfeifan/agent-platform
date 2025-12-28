import { Form, Input, Button, message } from 'antd';
import { useNavigate } from 'react-router-dom';
import { useEffect, useRef, useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { auth } from '../../utils/cloudbase';
import { handleError } from '../../utils/errorHandler';

export const LoginForm = () => {
  const navigate = useNavigate();
  const { login, isAuthenticated, isLoading } = useAuth();
  const [isPending, setIsPending] = useState(false);
  const [verificationId, setVerificationId] = useState<string | null>(null);
  const loginSuccessRef = useRef(false);

  // 监听认证状态，登录成功后等待用户信息加载完成再跳转
  useEffect(() => {
    if (loginSuccessRef.current && isAuthenticated && !isLoading) {
      navigate('/management');
      loginSuccessRef.current = false;
    }
  }, [isAuthenticated, isLoading, navigate]);

  const handleGetVerificationCode = async (phoneNumber: string) => {
    try {
      const verification = await auth.getVerification({
        phone_number: phoneNumber,
      });
      setVerificationId(verification.verification_id);
      message.success('验证码已发送');
    } catch (error: unknown) {
      handleError(error, '发送验证码失败，请重试');
    }
  };

  const onFinish = async (values: { phone_number: string; verification_code: string }) => {
    if (!verificationId) {
      message.error('请先获取验证码');
      return;
    }

    setIsPending(true);
    try {
      // 使用已保存的 verificationId 进行登录
      // CloudBase signInWithSms 需要 verificationInfo 对象
      const verificationInfo = {
        verification_id: verificationId,
      };

      // 使用短信验证码登录
      await auth.signInWithSms({
        verificationInfo,
        verificationCode: values.verification_code,
        phoneNum: values.phone_number,
      });

      // 获取 accessToken
      const { accessToken } = await auth.getAccessToken();
      if (accessToken) {
        login(accessToken);
        message.success('登录成功');
        loginSuccessRef.current = true;
      }
    } catch (error: unknown) {
      handleError(error, '登录失败，请检查验证码');
    } finally {
      setIsPending(false);
    }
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
        label="手机号"
        name="phone_number"
        rules={[
          { required: true, message: '请输入手机号' },
          { pattern: /^\+86\s?\d{11}$/, message: '请输入正确的手机号格式（+86 138xxxxxxxxx）' },
        ]}
      >
        <Input
          placeholder="+86 138xxxxxxxxx"
          addonAfter={
            <Button
              type="link"
              onClick={async () => {
                const phoneNumber = (document.querySelector('input[name="phone_number"]') as HTMLInputElement)?.value;
                if (phoneNumber) {
                  await handleGetVerificationCode(phoneNumber);
                } else {
                  message.error('请先输入手机号');
                }
              }}
            >
              获取验证码
            </Button>
          }
        />
      </Form.Item>

      <Form.Item
        label="验证码"
        name="verification_code"
        rules={[{ required: true, message: '请输入验证码' }]}
      >
        <Input placeholder="请输入验证码" maxLength={6} />
      </Form.Item>

      <Form.Item>
        <Button type="primary" htmlType="submit" block loading={isPending}>
          登录
        </Button>
      </Form.Item>
    </Form>
  );
};
