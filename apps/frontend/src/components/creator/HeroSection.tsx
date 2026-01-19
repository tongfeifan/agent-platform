import { Avatar, Typography, Space, Button, Tag, Grid, Tooltip } from 'antd';
import { UserOutlined, RocketOutlined, PlusOutlined, GithubOutlined, EditOutlined, WeiboOutlined, ZhihuOutlined, XOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import type { CreatorProfileResponse } from '../../api/management/types';
import { EditProfileModal } from './EditProfileModal';

const { Title, Text, Paragraph } = Typography;
const { useBreakpoint } = Grid;

type SocialPlatform = 'github' | 'x' | 'weibo' | 'zhihu';

const normalizePlatform = (name: string | undefined | null): SocialPlatform | undefined => {
  const raw = (name ?? '').trim().toLowerCase();
  if (!raw) return undefined;
  if (raw === 'github' || raw === 'git hub') return 'github';
  if (raw === 'x' || raw === 'twitter') return 'x';
  if (raw === 'weibo' || raw.includes('微博')) return 'weibo';
  if (raw === 'zhihu' || raw.includes('知乎')) return 'zhihu';
  return undefined;
};

const SOCIAL_META: Record<SocialPlatform, { label: string; icon: React.ReactNode }> = {
  github: { label: 'GitHub', icon: <GithubOutlined /> },
  x: { label: 'X', icon: <XOutlined /> },
  weibo: { label: '微博', icon: <WeiboOutlined /> },
  zhihu: { label: '知乎', icon: <ZhihuOutlined /> },
};

interface HeroSectionProps {
  creator: CreatorProfileResponse;
  isOwner?: boolean;
  onProfileUpdate?: () => void;
}

export const HeroSection = ({ creator, isOwner = false, onProfileUpdate }: HeroSectionProps) => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const screens = useBreakpoint();
  const [editModalVisible, setEditModalVisible] = useState(false);
  const isDesktop = !!screens.md;
  const socialLinks = (creator.external_links ?? []).flatMap((link) => {
    const platform = normalizePlatform(link?.name);
    const url = link?.url;
    if (!platform || !url) return [];
    return [{ platform, url }];
  });

  const handleCreateClick = () => {
    if (isAuthenticated) {
      navigate('/management/agents/new');
    } else {
      navigate('/login?redirect=/management/agents/new');
    }
  };

  const handleUseClick = () => {
    const element = document.getElementById('featured-section');
    if (element) {
        element.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const handleEditSuccess = () => {
    setEditModalVisible(false);
    onProfileUpdate?.();
  };

  return (
    <>
      <div style={{ 
        textAlign: isDesktop ? 'left' : 'center',
        padding: '48px 24px', 
        background: 'linear-gradient(180deg, #fff 0%, #f7f7f7 100%)',
        marginBottom: 32 
      }}>
        <div style={{ maxWidth: isDesktop ? 1100 : 800, margin: '0 auto' }}>
          {isDesktop ? (
            <div style={{ display: 'flex', gap: 48, alignItems: 'flex-start' }}>
              <div style={{ flex: '0 0 280px', textAlign: 'center' }}>
                <Avatar
                  size={120}
                  src={creator.avatar_url}
                  icon={<UserOutlined />}
                  style={{ marginBottom: 16, border: '4px solid #fff', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                />
                <div>
                  <Title level={2} style={{ margin: 0 }}>
                    {creator.nick_name}
                  </Title>
                  <Text type="secondary" style={{ fontSize: 16 }}>
                    @{creator.username}
                  </Text>
                </div>
              </div>

              <div style={{ flex: 1, minWidth: 0 }}>
                {isOwner && (
                  <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 8 }}>
                    <Button type="text" size="small" icon={<EditOutlined />} onClick={() => setEditModalVisible(true)}>
                      编辑资料
                    </Button>
                  </div>
                )}
                {creator.positioning && (
                  <Title level={4} style={{ fontWeight: 'normal', margin: '0 0 12px 0' }}>
                    "{creator.positioning}"
                  </Title>
                )}

                {creator.bio && (
                  <Paragraph type="secondary" style={{ fontSize: 16, margin: 0, whiteSpace: 'pre-line' }}>
                    {creator.bio}
                  </Paragraph>
                )}

                {creator.expertise_tags && creator.expertise_tags.length > 0 && (
                  <Space style={{ marginTop: 12 }} wrap size={[8, 8]}>
                    {creator.expertise_tags.map((tag) => (
                      <Tag key={tag} color="blue">
                        {tag}
                      </Tag>
                    ))}
                  </Space>
                )}

                {socialLinks.length > 0 && (
                  <div
                    style={{
                      marginTop: 8,
                      display: 'flex',
                      flexWrap: 'wrap',
                      gap: 8,
                      alignItems: 'center',
                    }}
                  >
                    {socialLinks.map(({ platform, url }, idx) => (
                      <Tooltip key={`${platform}-${idx}`} title={SOCIAL_META[platform].label}>
                        <Button
                          type="text"
                          shape="circle"
                          icon={SOCIAL_META[platform].icon}
                          href={url}
                          target="_blank"
                          rel="noreferrer"
                        />
                      </Tooltip>
                    ))}
                  </div>
                )}

                {!isOwner && (
                  <Space
                    size="large"
                    style={{ marginTop: 24, flexDirection: screens.xs ? 'column' : 'row', flexWrap: 'wrap' }}
                  >
                    <>
                      <Button
                        type="primary"
                        size="large"
                        shape="round"
                        icon={<RocketOutlined />}
                        onClick={handleUseClick}
                        style={{ minWidth: 200, height: 50, fontSize: 16 }}
                      >
                        开始使用精选智能体
                      </Button>
                      <Button
                        size="large"
                        shape="round"
                        icon={<PlusOutlined />}
                        onClick={handleCreateClick}
                        style={{ minWidth: 200, height: 50, fontSize: 16 }}
                      >
                        我也要创建智能体
                      </Button>
                    </>
                  </Space>
                )}
              </div>
            </div>
          ) : (
            <Space direction="vertical" size="middle" style={{ maxWidth: 800, width: '100%' }}>
              <Avatar
                size={120}
                src={creator.avatar_url}
                icon={<UserOutlined />}
                style={{ marginBottom: 16, border: '4px solid #fff', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
              />

              <div>
                <Title level={2} style={{ margin: 0 }}>
                  {creator.nick_name}
                </Title>
                <Text type="secondary" style={{ fontSize: 16 }}>
                  @{creator.username}
                </Text>
              </div>

              {isOwner && (
                <Button type="link" size="small" icon={<EditOutlined />} onClick={() => setEditModalVisible(true)}>
                  编辑资料
                </Button>
              )}

              {creator.positioning && (
                <Title level={4} style={{ fontWeight: 'normal', margin: '8px 0' }}>
                  "{creator.positioning}"
                </Title>
              )}

              {creator.bio && (
                <Paragraph type="secondary" style={{ maxWidth: 600, margin: '0 auto', fontSize: 16, whiteSpace: 'pre-line' }}>
                  {creator.bio}
                </Paragraph>
              )}

              {creator.expertise_tags && creator.expertise_tags.length > 0 && (
                <Space style={{ margin: '8px 0' }} wrap size={[8, 8]}>
                  {creator.expertise_tags.map((tag) => (
                    <Tag key={tag} color="blue">
                      {tag}
                    </Tag>
                  ))}
                </Space>
              )}

              {socialLinks.length > 0 && (
                <div
                  style={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    gap: 8,
                    justifyContent: 'center',
                    alignItems: 'center',
                  }}
                >
                  {socialLinks.map(({ platform, url }, idx) => (
                    <Tooltip key={`${platform}-${idx}`} title={SOCIAL_META[platform].label}>
                      <Button
                        type="text"
                        shape="circle"
                        icon={SOCIAL_META[platform].icon}
                        href={url}
                        target="_blank"
                        rel="noreferrer"
                      />
                    </Tooltip>
                  ))}
                </div>
              )}

              {!isOwner && (
                <Space size="large" style={{ marginTop: 24, flexDirection: screens.xs ? 'column' : 'row' }}>
                  <>
                    <Button
                      type="primary"
                      size="large"
                      shape="round"
                      icon={<RocketOutlined />}
                      onClick={handleUseClick}
                      style={{ minWidth: 200, height: 50, fontSize: 16 }}
                    >
                      开始使用精选智能体
                    </Button>
                    <Button
                      size="large"
                      shape="round"
                      icon={<PlusOutlined />}
                      onClick={handleCreateClick}
                      style={{ minWidth: 200, height: 50, fontSize: 16 }}
                    >
                      我也要创建智能体
                    </Button>
                  </>
                </Space>
              )}
            </Space>
          )}
        </div>
      </div>
      
      {isOwner && (
        <EditProfileModal
          visible={editModalVisible}
          onCancel={() => setEditModalVisible(false)}
          onSuccess={handleEditSuccess}
          initialValues={creator}
        />
      )}
    </>
  );
};
