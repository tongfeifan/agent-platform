import { Form, Input, Button, message } from 'antd';
import { useNavigate } from 'react-router-dom';
import { useState, useRef } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { auth } from '../../utils/cloudbase';
import { handleError } from '../../utils/errorHandler';

// 缓存 verificationInfo 的类型
interface VerificationInfo {
  verification_id: string;
  is_user?: boolean;
}

export const RegisterForm = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [isPending, setIsPending] = useState(false);
  const [verificationId, setVerificationId] = useState<string | null>(null);
  // 使用 ref 保存完整的 verificationInfo（用于登录）
  const verificationInfoRef = useRef<VerificationInfo | null>(null);

  const handleGetVerificationCode = async (phoneNumber: string) => {
    try {
      const verification = await auth.getVerification({
        phone_number: phoneNumber,
      });
      setVerificationId(verification.verification_id);
      // 保存完整的 verificationInfo
      verificationInfoRef.current = verification;
      message.success('验证码已发送');
    } catch (error: unknown) {
      handleError(error, '发送验证码失败，请重试');
    }
  };

  const onFinish = async (values: { phone_number: string; verification_code: string; name?: string }) => {
    if (!verificationId || !verificationInfoRef.current) {
      message.error('请先获取验证码');
      return;
    }

    setIsPending(true);
    try {
      const verificationInfo = verificationInfoRef.current;

      if (verificationInfo.is_user) {
        // 用户已存在，直接登录
        await auth.signInWithSms({
          verificationInfo,
          verificationCode: values.verification_code,
          phoneNum: values.phone_number,
        });
        message.success('该手机号已注册，已自动登录');
      } else {
        // 新用户，先验证验证码，再注册
        const verificationTokenRes = await auth.verify({
          verification_id: verificationId,
          verification_code: values.verification_code,
        });

        await auth.signUp({
          phone_number: values.phone_number,
          verification_code: values.verification_code,
          verification_token: verificationTokenRes.verification_token,
          name: values.name,
        });
        message.success('注册成功');
      }

      // 获取 accessToken
      const { accessToken } = await auth.getAccessToken();
      if (accessToken) {
        login(accessToken);
        navigate('/management');
      }
    } catch (error: unknown) {
      handleError(error, '注册失败，请重试');
    } finally {
      setIsPending(false);
    }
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

      <Form.Item label="昵称" name="name">
        <Input placeholder="请输入昵称（可选）" />
      </Form.Item>

      <Form.Item>
        <Button type="primary" htmlType="submit" block loading={isPending}>
          注册
        </Button>
      </Form.Item>
    </Form>
  );
};
