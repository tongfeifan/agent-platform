import { Tabs } from 'antd';
import { RocketOutlined, MessageOutlined, AppstoreOutlined } from '@ant-design/icons';
import { FeaturedTab } from './FeaturedTab';
import { PreviewTab } from './PreviewTab';
import { CatalogTab } from './CatalogTab';
import type { PublicAgentResponse } from '../../api/management/types';

interface ContentTabsProps {
  featuredAgents: PublicAgentResponse[];
  allAgents: PublicAgentResponse[];
}

export const ContentTabs = ({ featuredAgents, allAgents }: ContentTabsProps) => {
  const items = [
    {
      key: 'featured',
      label: (
        <span>
          <RocketOutlined /> 精选作品
        </span>
      ),
      children: <FeaturedTab agents={featuredAgents} />,
    },
    {
      key: 'preview',
      label: (
        <span>
          <MessageOutlined /> 能力预览
        </span>
      ),
      children: <PreviewTab agents={featuredAgents} />,
    },
    {
      key: 'catalog',
      label: (
        <span>
          <AppstoreOutlined /> 全部智能体
        </span>
      ),
      children: <CatalogTab agents={allAgents} />,
    },
  ];

  return (
    <div id="featured-section" style={{ maxWidth: 1200, margin: '0 auto', padding: '0 24px 80px' }}>
      <Tabs defaultActiveKey="featured" items={items} size="large" centered />
    </div>
  );
};


