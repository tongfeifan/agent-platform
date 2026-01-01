import { List, Button, Typography, Space } from 'antd';
import { PlusOutlined, MessageOutlined, ClockCircleOutlined } from '@ant-design/icons';
import {
  getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey,
  useGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGet,
} from '../../api/runtime/agents/agents';
import dayjs from 'dayjs';
import relativeTime from 'dayjs/plugin/relativeTime';
import 'dayjs/locale/zh-cn';
import './ChatThreadSidebar.css';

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
  const threadParams = { mode: mode };
  const { data: threadData, isLoading } = useGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGet(
    agentId,
    threadParams,
    {
      query: {
        queryKey: getGetAgentThreadsApiRuntimeAgentsAgentIdThreadsGetQueryKey(agentId, threadParams),
        refetchOnWindowFocus: true,
      }
    }
  );

  const threads = threadData?.threads || [];

  return (
    <div className="chat-thread-sidebar">
      <div className="chat-thread-sidebar__header">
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
      
      <div className="chat-thread-sidebar__list">
        <List
          loading={isLoading}
          dataSource={threads}
          renderItem={(item) => (
            <div
              key={item.thread_id}
              onClick={() => onThreadChange(item.thread_id)}
              className={[
                'chat-thread-sidebar__item',
                currentThreadId === item.thread_id ? 'chat-thread-sidebar__item--active' : '',
              ].filter(Boolean).join(' ')}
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
