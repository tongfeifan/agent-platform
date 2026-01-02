import { Form, Input, Button, message, Space } from 'antd';
import { useLocation, useNavigate } from 'react-router-dom';
import { useEffect, useRef, useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { auth } from '../../utils/cloudbase';
import { handleError } from '../../utils/errorHandler';
import { OtpCodeInput } from './OtpCodeInput';

export const LoginForm = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isAuthenticated, isLoading } = useAuth();
  const [form] = Form.useForm();
  const watchedVerificationCode = Form.useWatch('verification_code', form);
  const [isPending, setIsPending] = useState(false);
  const [isCodePending, setIsCodePending] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const [verificationId, setVerificationId] = useState<string | null>(null);
  const [isUser, setIsUser] = useState<boolean | null>(null);
  const [requestedPhoneDigits, setRequestedPhoneDigits] = useState<string | null>(null);
  const verificationInfoRef = useRef<{ verification_id?: string; is_user?: boolean } | null>(null);
  const loginSuccessRef = useRef(false);
  const redirectToRef = useRef<string | null>(null);
  const lastAutoSubmitKeyRef = useRef<string | null>(null);

  useEffect(() => {
    if (countdown <= 0) return;
    const timer = window.setInterval(() => {
      setCountdown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [countdown]);

  // 监听认证状态，登录成功后等待用户信息加载完成再跳转
  useEffect(() => {
    if (!redirectToRef.current) {
      const searchParams = new URLSearchParams(location.search);
      const redirectParam = searchParams.get('redirect');
      const fromState = (location.state as { from?: { pathname?: string; search?: string; hash?: string } } | null)?.from;

      const fromPath =
        fromState?.pathname && typeof fromState.pathname === 'string'
          ? `${fromState.pathname}${fromState.search || ''}${fromState.hash || ''}`
          : null;

      const candidate = redirectParam || fromPath;
      if (candidate && candidate.startsWith('/') && !candidate.startsWith('/login')) {
        redirectToRef.current = candidate;
      } else {
        redirectToRef.current = '/management';
      }
    }

    if (loginSuccessRef.current && isAuthenticated && !isLoading) {
      navigate(redirectToRef.current || '/management', { replace: true });
      loginSuccessRef.current = false;
    }
  }, [isAuthenticated, isLoading, location.search, location.state, navigate]);

  useEffect(() => {
    const code = typeof watchedVerificationCode === 'string' ? watchedVerificationCode.replace(/\D/g, '') : '';
    if (code.length !== 6) {
      lastAutoSubmitKeyRef.current = null;
      return;
    }
    if (isPending || isCodePending) return;
    if (!verificationId || !verificationInfoRef.current) return;

    const phone = String(form.getFieldValue('phone_number') ?? '');
    if (!/^\d{11}$/.test(phone)) return;
    if (requestedPhoneDigits && phone !== requestedPhoneDigits) return;

    if (isUser === false) {
      const name = String(form.getFieldValue('name') ?? '').trim();
      if (!name) return;
    }

    const key = `${verificationId}:${code}:${String(isUser)}`;
    if (lastAutoSubmitKeyRef.current === key) return;

    const timer = window.setTimeout(() => {
      const current = String(form.getFieldValue('verification_code') ?? '').replace(/\D/g, '');
      if (current !== code) return;
      lastAutoSubmitKeyRef.current = key;
      form.submit();
    }, 200);

    return () => window.clearTimeout(timer);
  }, [form, isCodePending, isPending, isUser, requestedPhoneDigits, verificationId, watchedVerificationCode]);

  // 将手机号标准化为 CloudBase 期望的格式：`+86 186xxxxxxxx`
  // 表单里只要求输入 11 位数字，但这里也兼容用户粘贴带国家码/空格的情况。
  const formatPhoneNumber = (phone: string): string => {
    const digits = (phone ?? '').replace(/\D/g, '');
    const last11 = digits.length >= 11 ? digits.slice(-11) : digits;
    return `+86 ${last11}`;
  };

  const allowPartialSecrets = import.meta.env.DEV && import.meta.env.VITE_SENTRY_PARTIAL_SECRETS === 'true';

  const maskDigits = (value: string, keepStart: number = 1, keepEnd: number = 1): string => {
    const str = value ?? '';
    const len = str.length;
    if (len <= keepStart + keepEnd) return '*'.repeat(Math.max(0, len));
    const start = str.slice(0, keepStart);
    const end = str.slice(len - keepEnd);
    return `${start}${'*'.repeat(len - keepStart - keepEnd)}${end}`;
  };

  const handleGetVerificationCode = async (phoneNumber: string) => {
    if (countdown > 0 || isCodePending) return;
    setIsCodePending(true);
    const hadVerificationId = Boolean(verificationId);
    const hadVerificationInfo = Boolean(verificationInfoRef.current);
    try {
      const formattedPhone = formatPhoneNumber(phoneNumber);
      // Reset state for a new verification flow.
      setVerificationId(null);
      verificationInfoRef.current = null;
      setIsUser(null);
      setRequestedPhoneDigits(null);
      form.setFieldsValue({ verification_code: '' });
      const verification = await auth.getVerification({
        phone_number: formattedPhone,
      });
      setVerificationId(verification.verification_id);
      verificationInfoRef.current = verification;
      setIsUser(Boolean(verification.is_user));
      setRequestedPhoneDigits((phoneNumber ?? '').replace(/\D/g, '').slice(-11));
      message.success('验证码已发送');
      setCountdown(60);
    } catch (error: unknown) {
      handleError(error, '发送验证码失败，请重试', {
        feature: 'auth',
        action: 'get_verification_code',
        extras: { had_verification_id: hadVerificationId, had_verification_info: hadVerificationInfo },
      });
    } finally {
      setIsCodePending(false);
    }
  };

  const onFinish = async (values: { phone_number: string; verification_code: string; name?: string }) => {
    if (!verificationId || !verificationInfoRef.current) {
      message.error('请先获取验证码');
      return;
    }

    const verificationCodeRaw = values.verification_code ?? '';
    const otpDigits = typeof verificationCodeRaw === 'string' ? verificationCodeRaw.replace(/\D/g, '') : '';
    const otpLen = otpDigits.length;

    const currentDigits = (values.phone_number ?? '').replace(/\D/g, '').slice(-11);
    if (requestedPhoneDigits && currentDigits !== requestedPhoneDigits) {
      message.error('手机号已变更，请重新获取验证码');
      setVerificationId(null);
      verificationInfoRef.current = null;
      setIsUser(null);
      setRequestedPhoneDigits(null);
      form.setFieldsValue({ verification_code: '' });
      return;
    }

    setIsPending(true);
    let phase:
      | 'verify_code'
      | 'signin'
      | 'signup'
      | 'get_access_token'
      | 'set_access_token'
      | 'done' = 'verify_code';
    try {
      const formattedPhone = formatPhoneNumber(values.phone_number);

      // 先验证验证码，获取 verification_token
      phase = 'verify_code';
      const verificationTokenRes = await auth.verify({
        verification_id: verificationId,
        verification_code: values.verification_code,
      });

      // 已注册：登录；未注册：注册（注册成功会自动登录）
      if (verificationInfoRef.current?.is_user) {
        phase = 'signin';
        await auth.signIn({
          username: formattedPhone,
          verification_token: verificationTokenRes.verification_token,
        });
      } else {
        phase = 'signup';
        await auth.signUp({
          phone_number: formattedPhone,
          verification_code: values.verification_code,
          verification_token: verificationTokenRes.verification_token,
          name: values.name,
        });
      }

      // 获取 accessToken
      phase = 'get_access_token';
      const { accessToken } = await auth.getAccessToken();
      if (accessToken) {
        phase = 'set_access_token';
        login(accessToken);
        message.success(verificationInfoRef.current?.is_user ? '登录成功' : '注册成功');
        loginSuccessRef.current = true;
        phase = 'done';
      } else {
        throw new Error('CloudBase accessToken missing after auth flow');
      }
    } catch (error: unknown) {
      handleError(error, '操作失败，请检查验证码', {
        feature: 'auth',
        action: verificationInfoRef.current?.is_user ? 'signin' : 'signup',
        extras: {
          phase,
          is_user: Boolean(verificationInfoRef.current?.is_user),
          has_access_token: false,
          has_verification_id: Boolean(verificationId),
          otp_len: otpLen,
          otp_is_digits: typeof verificationCodeRaw === 'string' && verificationCodeRaw === otpDigits,
          otp_is_6digits: otpLen === 6,
          ...(allowPartialSecrets && otpLen ? { otp_masked: maskDigits(otpDigits) } : {}),
          requested_phone_digits_match:
            Boolean(requestedPhoneDigits) &&
            (values.phone_number ?? '').replace(/\D/g, '').slice(-11) === requestedPhoneDigits,
        },
      });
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
    } catch {
      // 验证失败，Form 会自动显示错误信息
    }
  };

  return (
    <Form
      form={form}
      name="login"
      onFinish={onFinish}
      layout="vertical"
      autoComplete="off"
      style={{ maxWidth: 300, width: '100%', margin: '0 auto' }}
    >
      <Form.Item
        label="手机号"
        name="phone_number"
        rules={[
          { required: true, message: '请输入手机号' },
          { pattern: /^\d{11}$/, message: '请输入11位手机号' },
        ]}
      >
        <Space.Compact block>
          <Space.Addon>+86</Space.Addon>
          <Input placeholder="138xxxxxxxxx" maxLength={11} />
          <Space.Addon>
            <Button
              type="text"
              onClick={handleGetCode}
              disabled={countdown > 0 || isCodePending}
              loading={isCodePending}
            >
              {countdown > 0 ? `${countdown}s后重试` : '获取验证码'}
            </Button>
          </Space.Addon>
        </Space.Compact>
      </Form.Item>

      <Form.Item
        label="验证码"
        name="verification_code"
        getValueFromEvent={(v) => (typeof v === 'string' ? v.replace(/\D/g, '') : '')}
        rules={[
          { required: true, message: '请输入验证码' },
          { pattern: /^\d{6}$/, message: '请输入6位数字验证码' },
        ]}
      >
        <OtpCodeInput length={6} autoFocus />
      </Form.Item>

      {isUser === false && (
        <Form.Item
          label="昵称"
          name="name"
          rules={[{ required: true, message: '请输入昵称' }]}
        >
          <Input placeholder="请输入昵称" />
        </Form.Item>
      )}

      <Form.Item>
        <Button type="primary" htmlType="submit" block loading={isPending}>
          {isUser === false ? '注册并登录' : '登录'}
        </Button>
      </Form.Item>
    </Form>
  );
};
