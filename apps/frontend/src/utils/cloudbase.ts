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
// SDK 的类型定义不覆盖全部登录方法（如短信验证码流程），这里保持为 any，避免生产构建被类型阻塞
export const auth: any = app.auth();

