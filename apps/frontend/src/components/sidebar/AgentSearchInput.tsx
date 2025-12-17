import { Input } from 'antd';
import { SearchOutlined } from '@ant-design/icons';

interface AgentSearchInputProps {
  value: string;
  onChange: (value: string) => void;
}

export const AgentSearchInput = ({ value, onChange }: AgentSearchInputProps) => {
  return (
    <Input
      placeholder="搜索智能体..."
      prefix={<SearchOutlined />}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      allowClear
      size="small"
      style={{ marginBottom: 6 }}
    />
  );
};

