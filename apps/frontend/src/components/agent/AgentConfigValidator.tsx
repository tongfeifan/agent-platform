import { Alert } from 'antd';
import { CloseCircleOutlined } from '@ant-design/icons';
import { useState, useEffect, useRef, useMemo } from 'react';
import { useValidateAgentConfigApiManagementAgentsAgentIdConfigValidatePost } from '../../api/management/agents/agents';
import type { AgentConfigUpdate } from '../../api/management/types';

interface AgentConfigValidatorProps {
  agentId: number;
  config: AgentConfigUpdate;
}

export const AgentConfigValidator = ({
  agentId,
  config,
}: AgentConfigValidatorProps) => {
  const [validationResult, setValidationResult] = useState<{
    status: 'error' | null;
    message: string;
  }>({ status: null, message: '' });
  const validateTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const configRef = useRef<string>('');

  const validateMutation =
    useValidateAgentConfigApiManagementAgentsAgentIdConfigValidatePost({
      mutation: {
        onSuccess: () => {
          setValidationResult({ status: null, message: '' });
        },
        onError: (error: unknown) => {
          let errorMessage = '配置验证失败';
          if (error && typeof error === 'object' && 'response' in error) {
            const axiosError = error as { response?: { data?: { detail?: string } } };
            errorMessage = axiosError.response?.data?.detail || errorMessage;
          }
          setValidationResult({
            status: 'error',
            message: errorMessage,
          });
        },
      },
    });

  // Memoize config string for comparison
  const configString = useMemo(
    () => JSON.stringify(config.config),
    [config.config]
  );

  // Auto-validate when config changes (debounced)
  useEffect(() => {
    // Skip if config hasn't changed
    if (configRef.current === configString) {
      return;
    }

    configRef.current = configString;

    // Clear existing timeout
    if (validateTimeoutRef.current) {
      clearTimeout(validateTimeoutRef.current);
    }

    // Set new timeout for debounced validation
    validateTimeoutRef.current = setTimeout(() => {
      if (config.config.instructions && config.config.instructions.trim()) {
        // Only validate if instructions are provided
        setValidationResult({ status: null, message: '' });
        validateMutation.mutate({ agentId, data: config });
      } else {
        setValidationResult({ status: null, message: '' });
      }
    }, 1000); // Validate after 1 second of no changes

    return () => {
      if (validateTimeoutRef.current) {
        clearTimeout(validateTimeoutRef.current);
      }
    };
  }, [configString, agentId, config, validateMutation]);

  if (!validationResult.status) {
    return null;
  }

  return (
    <>
      {validationResult.status === 'error' && (
        <Alert
          message="验证失败"
          description={validationResult.message}
          type="error"
          icon={<CloseCircleOutlined />}
          showIcon
          closable
          onClose={() =>
            setValidationResult({ status: null, message: '' })
          }
        />
      )}
    </>
  );
};
