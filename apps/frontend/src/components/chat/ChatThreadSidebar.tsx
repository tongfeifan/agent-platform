import { List, Button, Typography, Space } from 'antd';
import { PlusOutlined, MessageOutlined, ClockCircleOutlined } from '@ant-design/icons';
import {
  getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey,
  useGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGet,
} from '../../api/runtime/agents/agents';
import dayjs from 'dayjs';
import relativeTime from 'dayjs/plugin/relativeTime';
import 'dayjs/locale/zh-cn';

dayjs.extend(relativeTime);
dayjs.locale('zh-cn');

const { Text } = Typography;

interface ChatThreadSidebarProps {
  agentId: number;
  currentThreadId: string | null;
  mode?: 'published' | 'debug';
  onThreadChange: (threadId: string) => void;
  onNewThread: () => void;
}

export const ChatThreadSidebar: React.FC<ChatThreadSidebarProps> = ({
  agentId,
  currentThreadId,
  mode = 'published',
  onThreadChange,
  onNewThread,
}) => {
  const { data: threadData, isLoading } = useGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGet(
    agentId,
    { mode: mode },
    {
      query: {
        queryKey: getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey(agentId, { mode }),
        enabled: !!agentId,
        refetchOnWindowFocus: true,
      }
    }
  );

  const threads = threadData?.threads || [];

  return (
    <div style={{ 
      width: 260, 
      height: '100%', 
      display: 'flex', 
      flexDirection: 'column', 
      borderRight: '1px solid #f0f0f0',
      background: '#fff'
    }}>
      <div style={{ padding: '16px 12px', borderBottom: '1px solid #f0f0f0' }}>
        <Button 
          type="primary" 
          icon={<PlusOutlined />} 
          block 
          onClick={onNewThread}
          style={{ height: 40, borderRadius: 8 }}
        >
          开启新对话
        </Button>
      </div>
      
      <div style={{ flex: 1, overflowY: 'auto', padding: '12px 0' }}>
        <List
          loading={isLoading}
          dataSource={threads}
          renderItem={(item) => (
            <div
              key={item.thread_id}
              onClick={() => onThreadChange(item.thread_id)}
              style={{
                padding: '12px 16px',
                cursor: 'pointer',
                background: currentThreadId === item.thread_id ? '#f0f7ff' : 'transparent',
                borderLeft: currentThreadId === item.thread_id ? '4px solid #1890ff' : '4px solid transparent',
                transition: 'all 0.2s',
                marginBottom: 4,
              }}
              onMouseEnter={(e) => {
                if (currentThreadId !== item.thread_id) {
                  e.currentTarget.style.background = '#f5f5f5';
                }
              }}
              onMouseLeave={(e) => {
                if (currentThreadId !== item.thread_id) {
                  e.currentTarget.style.background = 'transparent';
                }
              }}
            >
              <Space direction="vertical" size={2} style={{ width: '100%' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <Text strong ellipsis style={{ fontSize: 14, flex: 1, marginRight: 8 }}>
                    {item.title || '新对话'}
                  </Text>
                  <MessageOutlined style={{ fontSize: 12, color: '#bfbfbf' }} />
                </div>
                <div style={{ display: 'flex', alignItems: 'center', color: '#8c8c8c', fontSize: 12 }}>
                  <ClockCircleOutlined style={{ marginRight: 4 }} />
                  <span>{dayjs(item.last_message_at).fromNow()}</span>
                  <span style={{ marginLeft: 'auto' }}>{item.message_count} 条消息</span>
                </div>
              </Space>
            </div>
          )}
          locale={{ emptyText: <div style={{ padding: 40, color: '#bfbfbf' }}>暂无对话历史</div> }}
        />
      </div>
    </div>
  );
};

