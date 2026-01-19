import { useState, useMemo } from 'react';
import { Row, Col, Input, Select, Empty, Space } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import { FeaturedAgentCard } from './FeaturedAgentCard';
import type { PublicAgentResponse } from '../../api/management/types';

interface CatalogTabProps {
  agents: PublicAgentResponse[];
}

export const CatalogTab = ({ agents }: CatalogTabProps) => {
  const [searchText, setSearchText] = useState('');
  const [selectedTag, setSelectedTag] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<'hot' | 'new'>('hot');

  // Extract all unique tags
  const allTags = useMemo(() => {
    const tags = new Set<string>();
    agents.forEach(a => a.tags?.forEach(t => tags.add(t)));
    return Array.from(tags);
  }, [agents]);

  const filteredAgents = useMemo(() => {
    let result = [...agents];

    // Filter by search
    if (searchText) {
      const lower = searchText.toLowerCase();
      result = result.filter(a => 
        a.name.toLowerCase().includes(lower) || 
        a.description?.toLowerCase().includes(lower)
      );
    }

    // Filter by tag
    if (selectedTag) {
      result = result.filter(a => a.tags?.includes(selectedTag));
    }

    // Sort
    result.sort((a, b) => {
      if (sortBy === 'hot') {
        return (b.use_count || 0) - (a.use_count || 0);
      } else {
        // new
        return new Date(b.published_at || 0).getTime() - new Date(a.published_at || 0).getTime();
      }
    });

    return result;
  }, [agents, searchText, selectedTag, sortBy]);

  return (
    <div>
      <Space style={{ marginBottom: 24, flexWrap: 'wrap' }} size="middle">
        <Input 
          placeholder="搜索智能体..." 
          prefix={<SearchOutlined />} 
          style={{ width: 240 }}
          value={searchText}
          onChange={e => setSearchText(e.target.value)}
          allowClear
        />
        
        <Select
          placeholder="全部标签"
          style={{ width: 160 }}
          allowClear
          options={allTags.map(t => ({ label: t, value: t }))}
          onChange={setSelectedTag}
          value={selectedTag}
        />

        <Select
          value={sortBy}
          style={{ width: 120 }}
          onChange={setSortBy}
          options={[
            { label: '最热门', value: 'hot' },
            { label: '最新发布', value: 'new' },
          ]}
        />
      </Space>

      {filteredAgents.length > 0 ? (
        <Row gutter={[24, 24]}>
          {filteredAgents.map((agent) => (
            <Col xs={24} md={12} lg={8} key={agent.id}>
              <FeaturedAgentCard agent={agent} />
            </Col>
          ))}
        </Row>
      ) : (
        <Empty description="未找到相关智能体" />
      )}
    </div>
  );
};


