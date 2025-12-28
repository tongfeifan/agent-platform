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
  const [form] = Form.useForm();
  const [isPending, setIsPending] = useState(false);
  const [verificationId, setVerificationId] = useState<string | null>(null);
  // 使用 ref 保存完整的 verificationInfo（用于判断是否已注册）
  const verificationInfoRef = useRef<VerificationInfo | null>(null);

  // 将用户输入的纯数字手机号转换为 +86 格式
  const formatPhoneNumber = (phone: string): string => {
    // 移除所有非数字字符
    const digits = phone.replace(/\D/g, '');
    // 如果以 86 开头，移除它（避免重复）
    const cleanDigits = digits.startsWith('86') ? digits.slice(2) : digits;
    // 返回 +86 格式
    return `+86${cleanDigits}`;
  };

  const handleGetVerificationCode = async (phoneNumber: string) => {
    try {
      const formattedPhone = formatPhoneNumber(phoneNumber);
      const verification = await auth.getVerification({
        phone_number: formattedPhone,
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
      const formattedPhone = formatPhoneNumber(values.phone_number);

      // 先验证验证码，获取 verification_token（注册/登录都需要）
      const verificationTokenRes = await auth.verify({
        verification_id: verificationId,
        verification_code: values.verification_code,
      });

      if (verificationInfo.is_user) {
        // 用户已存在，直接登录
        await auth.signIn({
          verification_token: verificationTokenRes.verification_token,
        });
        message.success('该手机号已注册，已自动登录');
      } else {
        // 新用户注册（手机号验证码注册）
        await auth.signUp({
          phone_number: formattedPhone,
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

  const handleGetCode = async () => {
    try {
      // 先验证手机号字段
      await form.validateFields(['phone_number']);
      const phoneNumber = form.getFieldValue('phone_number');
      if (phoneNumber && /^\d{11}$/.test(phoneNumber)) {
        await handleGetVerificationCode(phoneNumber);
      } else {
        message.error('请输入11位手机号');
      }
    } catch (error) {
      // 验证失败，Form 会自动显示错误信息
    }
  };

  return (
    <Form
      form={form}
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
          { pattern: /^\d{11}$/, message: '请输入11位手机号' },
        ]}
      >
        <Input
          placeholder="138xxxxxxxxx"
          addonBefore="+86"
          addonAfter={
            <Button
              type="link"
              onClick={handleGetCode}
            >
              获取验证码
            </Button>
          }
          maxLength={11}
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
