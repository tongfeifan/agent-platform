import { Card, Space, Spin, Form } from 'antd';
import { useEffect, useMemo, useRef } from 'react';
import { getGetAgentConfigApiManagementAgentsAgentIdConfigGetQueryKey, useGetAgentConfigApiManagementAgentsAgentIdConfigGet, useUpdateAgentConfigApiManagementAgentsAgentIdConfigPut } from '../../api/management/agents/agents';
import { AgentConfigForm } from './AgentConfigForm';
import { AgentConfigValidator } from './AgentConfigValidator';
import { PermissionGuard } from '../permissions/PermissionGuard';
import { useWorkspace } from '../../contexts/workspaceContextStore';
import type { AgentConfigUpdate } from '../../api/management/types';
import type { FormInstance } from 'antd';
import { notifyError, notifySuccess } from '../../utils/notify';

interface AgentConfigEditorProps {
  agentId: number;
}

// Real-time validator component that watches form values
const RealTimeValidator = ({
  agentId,
  form,
}: {
  agentId: number;
  form: FormInstance;
}) => {
  const name = Form.useWatch('name', form);
  const description = Form.useWatch('description', form);
  const instructions = Form.useWatch('instructions', form);
  const tools = Form.useWatch('tools', form);
  const subagents = Form.useWatch('subagents', form);

  const currentConfig: AgentConfigUpdate = useMemo(
    () => ({
      config: {
        name: typeof name === 'string' ? name : '',
        description: typeof description === 'string' ? description : '',
        instructions: typeof instructions === 'string' ? instructions : '',
        tools: Array.isArray(tools) ? tools : [],
        subagents: Array.isArray(subagents) ? subagents : [],
      },
    }),
    [name, description, instructions, tools, subagents]
  );

  return <AgentConfigValidator agentId={agentId} config={currentConfig} />;
};

export const AgentConfigEditor = ({ agentId }: AgentConfigEditorProps) => {
  const [form] = Form.useForm();
  const { currentWorkspace } = useWorkspace();
  const saveTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const isInitialLoadRef = useRef(true);

  const {
    data: config,
    isLoading,
    refetch: refreshConfig,
  } = useGetAgentConfigApiManagementAgentsAgentIdConfigGet(agentId, {
    query: {
      queryKey: getGetAgentConfigApiManagementAgentsAgentIdConfigGetQueryKey(agentId),
      enabled: !!agentId,
    },
  });

  const updateMutation = useUpdateAgentConfigApiManagementAgentsAgentIdConfigPut({
    mutation: {
      onSuccess: () => {
        notifySuccess('配置已自动保存');
        refreshConfig();
      },
      onError: (error) => {
        notifyError(error, '配置保存失败');
      },
    },
  });

  useEffect(() => {
    // 当 agentId 变化时，重置初始加载标志
    isInitialLoadRef.current = true;
  }, [agentId]);

  useEffect(() => {
    if (config && isInitialLoadRef.current) {
      form.setFieldsValue({
        name: config.name || '',
        description: config.description || '',
        instructions: config.instructions || '',
        tools: config.tools || [],
        subagents: config.subagents || [],
      });
      isInitialLoadRef.current = false;
    }
  }, [config, form, agentId]);

  const handleAutoSave = async () => {
    try {
      // Clear existing timeout
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current);
      }

      // Set new timeout for debounced save
      saveTimeoutRef.current = setTimeout(async () => {
        try {
          const values = await form.validateFields();

          const configUpdate: AgentConfigUpdate = {
            config: {
              name: values.name,
              description: values.description,
              instructions: values.instructions,
              tools: values.tools || [],
              subagents: values.subagents || [],
            },
          };

          await updateMutation.mutateAsync({ agentId, data: configUpdate });
        } catch (error) {
          if (error && typeof error === 'object' && 'errorFields' in error) {
            // Form validation errors, don't save
            return;
          }
          // Error handled by mutation
        }
      }, 1500); // Save after 1.5 seconds of no changes
    } catch {
      // Ignore validation errors during typing
    }
  };

  useEffect(() => {
    // Cleanup timeout on unmount
    return () => {
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current);
      }
    };
  }, []);

  if (isLoading) {
    return (
      <div style={{ textAlign: 'center', padding: '24px' }}>
        <Spin />
      </div>
    );
  }

  return (
    <PermissionGuard
      requiredRole="developer"
      workspaceId={currentWorkspace?.id ?? null}
      fallback={
        <Card size="small">
          <div style={{ textAlign: 'center', padding: '24px', color: '#8c8c8c' }}>
            您没有权限编辑配置
          </div>
        </Card>
      }
    >
      <Card
        size="small"
        title="智能体建设"
        extra={
          updateMutation.isPending && (
            <span style={{ color: '#8c8c8c', fontSize: '12px' }}>保存中...</span>
          )
        }
      >
        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          {isLoading ? (
            <div style={{ textAlign: 'center', padding: '24px' }}>
              <Spin />
            </div>
          ) : (
            <>
              <AgentConfigForm
                form={form}
                initialValues={config}
                onValuesChange={handleAutoSave}
              />
              <RealTimeValidator agentId={agentId} form={form} />
            </>
          )}
        </Space>
      </Card>
    </PermissionGuard>
  );
};
