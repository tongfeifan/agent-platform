import { useCallback, useEffect, useState } from 'react';

const debugThreadStorageKey = (agentId: number) => `agent-platform:debug-thread:${agentId}`;

const getOrCreateUuid = (): string => {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

const loadDebugThreadId = (agentId: number): string | null => {
  try {
    return window.localStorage.getItem(debugThreadStorageKey(agentId));
  } catch {
    return null;
  }
};

const saveDebugThreadId = (agentId: number, threadId: string): void => {
  try {
    window.localStorage.setItem(debugThreadStorageKey(agentId), threadId);
  } catch {
    // ignore
  }
};

export const useDebugThread = (agentId: number | null) => {
  const [debugThreadId, setDebugThreadId] = useState<string | null>(null);

  useEffect(() => {
    if (!agentId) {
      setDebugThreadId(null);
      return;
    }

    const stored = loadDebugThreadId(agentId);
    const next = stored || getOrCreateUuid();
    if (!stored) saveDebugThreadId(agentId, next);
    setDebugThreadId(next);
  }, [agentId]);

  const newDebugThread = useCallback(() => {
    if (!agentId) return;
    const next = getOrCreateUuid();
    saveDebugThreadId(agentId, next);
    setDebugThreadId(next);
  }, [agentId]);

  return { debugThreadId, newDebugThread };
};

