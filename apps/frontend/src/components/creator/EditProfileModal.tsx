import { Modal, Form, Input, Select, Button, Space, message, Tooltip } from 'antd';
import { MinusCircleOutlined, PlusOutlined } from '@ant-design/icons';
import { useEffect } from 'react';
import { useUpdateCurrentUserProfileApiManagementUsersMeProfilePut } from '../../api/management/users/users';
import type { CreatorProfileResponse } from '../../api/management/types';

type SocialPlatform = 'github' | 'x' | 'weibo' | 'zhihu';

const PLATFORM_OPTIONS: Array<{ value: SocialPlatform; label: string; placeholder: string }> = [
  { value: 'github', label: 'GitHub', placeholder: 'https://github.com/yourname' },
  { value: 'x', label: 'X', placeholder: 'https://x.com/yourname' },
  { value: 'weibo', label: '微博', placeholder: 'https://weibo.com/yourname' },
  { value: 'zhihu', label: '知乎', placeholder: 'https://www.zhihu.com/people/yourname' },
];

const normalizePlatform = (name: string | undefined | null): SocialPlatform | undefined => {
  const raw = (name ?? '').trim().toLowerCase();
  if (!raw) return undefined;
  if (raw === 'github' || raw === 'git hub') return 'github';
  if (raw === 'x' || raw === 'twitter') return 'x';
  if (raw === 'weibo' || raw.includes('微博')) return 'weibo';
  if (raw === 'zhihu' || raw.includes('知乎')) return 'zhihu';
  return undefined;
};

interface EditProfileModalProps {
  visible: boolean;
  onCancel: () => void;
  onSuccess: () => void;
  initialValues: CreatorProfileResponse;
}

export const EditProfileModal = ({ visible, onCancel, onSuccess, initialValues }: EditProfileModalProps) => {
  const [form] = Form.useForm();
  const { mutateAsync: updateProfile, isPending } = useUpdateCurrentUserProfileApiManagementUsersMeProfilePut();
  const externalLinks = Form.useWatch('external_links', form) ?? [];
  const usedPlatforms = new Set(
    (externalLinks as Array<{ name?: SocialPlatform }>).map((item) => item?.name).filter(Boolean)
  );

  useEffect(() => {
    if (visible && initialValues) {
      const normalizedExternalLinks =
        (initialValues.external_links || [])
          .map((link) => {
            const platform = normalizePlatform(link?.name);
            const url = link?.url;
            if (!platform || !url) return null;
            return { name: platform, url };
          })
          .filter((link): link is { name: SocialPlatform; url: string } => !!link) ?? [];

      const dropped = (initialValues.external_links || []).length - normalizedExternalLinks.length;
      if (dropped > 0) {
        message.warning('已忽略不支持的社交链接（仅支持 GitHub / X / 微博 / 知乎）');
      }

      form.setFieldsValue({
        ...initialValues,
        expertise_tags: initialValues.expertise_tags || [],
        external_links: normalizedExternalLinks,
      });
    }
  }, [visible, initialValues, form]);

  const handleOk = async () => {
    try {
      const values = await form.validateFields();
      await updateProfile({ data: values });
      message.success('个人资料更新成功');
      onSuccess();
    } catch (error) {
      // Form validation error or API error
      console.error(error);
    }
  };

  return (
    <Modal
      title="编辑个人资料"
      open={visible}
      onOk={handleOk}
      onCancel={onCancel}
      confirmLoading={isPending}
      width={600}
      okText="保存"
      cancelText="取消"
    >
      <Form
        form={form}
        layout="vertical"
        initialValues={{
          expertise_tags: [],
          external_links: [],
        }}
      >
        <Form.Item
          label="昵称"
          name="nick_name"
          rules={[{ required: true, message: '请输入昵称' }]}
        >
          <Input placeholder="请输入昵称" maxLength={50} />
        </Form.Item>

        <Form.Item
          label="一句话定位"
          name="positioning"
          rules={[{ max: 50, message: '最多50个字符' }]}
        >
          <Input placeholder="例如：AI 应用开发者 / 效率工具达人" />
        </Form.Item>

        <Form.Item
          label="头像链接"
          name="avatar_url"
          rules={[{ type: 'url', message: '请输入有效的URL' }]}
        >
          <Input placeholder="请输入头像图片URL" />
        </Form.Item>

        <Form.Item
          label="个人简介"
          name="bio"
          rules={[{ max: 200, message: '最多200个字符' }]}
        >
          <Input.TextArea placeholder="介绍一下你自己..." rows={4} maxLength={200} showCount />
        </Form.Item>

        <Form.Item
          label="擅长领域标签"
          name="expertise_tags"
        >
          <Select
            mode="tags"
            placeholder="输入标签并回车，例如：AI写作, Python"
            style={{ width: '100%' }}
            tokenSeparators={[',']}
          />
        </Form.Item>

        <Form.List name="external_links">
          {(fields, { add, remove }) => (
            <>
              <div style={{ marginBottom: 8 }}>社交链接：</div>
              {fields.map(({ key, name, ...restField }) => (
                <Space key={key} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
                  <Form.Item
                    {...restField}
                    name={[name, 'name']}
                    rules={[{ required: true, message: '请选择平台' }]}
                    noStyle
                  >
                    <Select
                      placeholder="平台"
                      style={{ width: 140 }}
                      options={PLATFORM_OPTIONS.map((opt) => ({
                        value: opt.value,
                        label: opt.label,
                        disabled: usedPlatforms.has(opt.value) && (externalLinks?.[name]?.name as SocialPlatform) !== opt.value,
                      }))}
                    />
                  </Form.Item>
                  <Form.Item
                    {...restField}
                    name={[name, 'url']}
                    rules={[{ required: true, message: '链接' }, { type: 'url', message: '无效URL' }]}
                    noStyle
                  >
                    <Input
                      placeholder={
                        PLATFORM_OPTIONS.find((opt) => opt.value === (externalLinks?.[name]?.name as SocialPlatform))
                          ?.placeholder ?? '链接 URL'
                      }
                      style={{ width: 320 }}
                    />
                  </Form.Item>
                  <Tooltip title="移除">
                    <MinusCircleOutlined onClick={() => remove(name)} />
                  </Tooltip>
                </Space>
              ))}
              <Form.Item>
                <Button
                  type="dashed"
                  onClick={() => add()}
                  block
                  icon={<PlusOutlined />}
                  disabled={fields.length >= PLATFORM_OPTIONS.length}
                >
                  添加社交链接
                </Button>
              </Form.Item>
            </>
          )}
        </Form.List>
      </Form>
    </Modal>
  );
};

