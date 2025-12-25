import React from 'react';
import type { ThoughtChainItemType } from '@ant-design/x';
import XMarkdown from '@ant-design/x-markdown';
import type { 
  ChatMessage, 
  ExecutionStep, 
  ToolCall, 
  ToolCallStatus 
} from './types';
import type { ChatMessage as ApiChatMessage } from '../../api/runtime/types';

/**
 * 将 API 返回的聊天历史消息转换为 useXChat 需要的格式
 */
export const convertHistoryToDefaultMessages = (
  apiMessages: ApiChatMessage[]
): Array<{ id: number | string; message: ChatMessage; status: 'success' }> => {
  return apiMessages.map((apiMsg, index) => {
    const content = apiMsg.content as unknown as {
      text?: string;
      execution_steps?: ExecutionStep[];
      ext_text?: string;
      tool_calls?: ToolCall[];
    };
    return {
      id: `history-${index}`, // 为历史消息生成唯一 ID
      message: {
        content: {
          text: content.text || '',
          execution_steps: content.execution_steps || [],
        },
        role: apiMsg.role,
      },
      status: 'success' as const,
    };
  });
};

/**
 * 判断工具调用/结果是否值得渲染
 */
const shouldRenderToolCall = (tc: ToolCall | undefined): boolean => {
  if (!tc) return false;
  const hasName = Boolean(tc.name && tc.name.trim());
  const hasResult = tc.result !== undefined && tc.result !== null && String(tc.result).length > 0;
  const hasArgs = (() => {
    if (tc.args === undefined || tc.args === null) return false;
    try {
      const s = JSON.stringify(tc.args);
      return s !== '{}' && s !== '[]' && s !== 'null' && s !== '""';
    } catch {
      return true;
    }
  })();
  return hasName || hasResult || hasArgs;
};

/**
 * 获取 ThoughtChain 渲染项
 */
export const getThoughtChainItems = (
  executionSteps: ExecutionStep[],
  status: string | undefined
): ThoughtChainItemType[] => {
  // 过滤出有效的执行步骤
  const validSteps = executionSteps.filter(step => {
    if (step.type === 'thinking') {
      return Boolean(step.content && step.content.trim());
    }
    if (step.type === 'tool_call' || step.type === 'tool_result') {
      return shouldRenderToolCall(step.tool_call);
    }
    return false;
  });

  // 转换为 ThoughtChain items
  return validSteps.map((step, index) => {
    if (step.type === 'thinking') {
      return {
        key: `thinking-${step.timestamp}-${index}`,
        title: '深度思考',
        status: (status === 'updating' ? 'loading' : 'success') as 'loading' | 'success',
        collapsible: true,
        content: (
          <XMarkdown 
            content={step.content || ''} 
            streaming={{ hasNextChunk: status === 'updating', enableAnimation: true }}
          />
        ),
      };
    } else if (step.type === 'tool_call') {
      const tc = step.tool_call!;
      const argsText = (() => {
        if (tc.args === undefined || tc.args === null) return '';
        try {
          const s = JSON.stringify(tc.args, null, 2);
          return s === '{}' || s === '[]' || s === 'null' || s !== '""' ? '' : s;
        } catch {
          return String(tc.args);
        }
      })();
      return {
        key: `tool-call-${tc.id}-${index}`,
        title: tc.name || '工具调用',
        status: 'loading' as 'loading',
        collapsible: true,
        description: argsText ? <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{argsText}</pre> : undefined,
      };
    } else {
      // tool_result
      const tc = step.tool_call!;
      const argsText = (() => {
        if (tc.args === undefined || tc.args === null) return '';
        try {
          const s = JSON.stringify(tc.args, null, 2);
          return s === '{}' || s === '[]' || s === 'null' || s === '""' ? '' : s;
        } catch {
          return String(tc.args);
        }
      })();
      const resultText = tc.result ? String(tc.result) : '';
      const statusMap: Record<ToolCallStatus, 'loading' | 'success' | 'error'> = {
        calling: 'loading',
        completed: 'success',
        error: 'error',
      };
      return {
        key: `tool-result-${tc.id}-${index}`,
        title: tc.name || '工具结果',
        status: statusMap[tc.status] || 'success',
        collapsible: true,
        description: argsText ? <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{argsText}</pre> : undefined,
        content: resultText ? <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{resultText}</pre> : undefined,
      };
    }
  });
};

