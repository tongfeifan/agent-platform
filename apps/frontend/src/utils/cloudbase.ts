import cloudbase from '@cloudbase/js-sdk';

// 从环境变量获取配置（需要在 vite.config.ts 或 .env 中配置）
const CLOUDBASE_ENV = import.meta.env.VITE_CLOUDBASE_ENV || '';
const CLOUDBASE_REGION = import.meta.env.VITE_CLOUDBASE_REGION || 'ap-shanghai';

if (!CLOUDBASE_ENV) {
  console.warn('VITE_CLOUDBASE_ENV is not set');
}

// 初始化 CloudBase 应用
export const app = cloudbase.init({
  env: CLOUDBASE_ENV,
  region: CLOUDBASE_REGION,
});

// 导出 auth 对象供全局使用
export type CloudBaseAuth = {
  getAccessToken: () => Promise<{ accessToken?: string }>;
  getVerification: (params: { phone_number: string }) => Promise<{ verification_id: string; is_user?: boolean }>;
  verify: (params: { verification_id: string; verification_code: string }) => Promise<{ verification_token: string }>;
  signIn: (params: { username: string; verification_token: string }) => Promise<unknown>;
  signUp: (params: {
    phone_number: string;
    verification_code: string;
    verification_token: string;
    name?: string;
  }) => Promise<unknown>;
  signOut: () => Promise<unknown>;
};

export const auth = app.auth() as unknown as CloudBaseAuth;
