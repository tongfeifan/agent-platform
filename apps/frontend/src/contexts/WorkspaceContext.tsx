import { useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import { workspaceStorage } from '../utils/storage';
import {
  getGetWorkspacesApiManagementWorkspacesGetQueryKey,
  useGetWorkspacesApiManagementWorkspacesGet,
} from '../api/management/workspaces/workspaces';
import { useAuth } from './authContextStore';
import { WorkspaceContext } from './workspaceContextStore';

export const WorkspaceProvider = ({ children }: { children: ReactNode }) => {
  const { isAuthenticated } = useAuth();
  const [currentWorkspaceId, setCurrentWorkspaceId] = useState<number | null>(() => {
    return workspaceStorage.get();
  });

  const {
    data: workspaces = [],
    isLoading,
    refetch,
  } = useGetWorkspacesApiManagementWorkspacesGet(undefined, {
    query: {
      queryKey: getGetWorkspacesApiManagementWorkspacesGetQueryKey(undefined),
      enabled: isAuthenticated,
    },
  });

  const currentWorkspace =
    currentWorkspaceId !== null
      ? workspaces.find((ws) => ws.id === currentWorkspaceId) || null
      : null;

  // Auto-select first workspace if no current workspace is set
  useEffect(() => {
    if (!isLoading && workspaces.length > 0 && currentWorkspaceId === null) {
      const firstWorkspace = workspaces[0];
      if (firstWorkspace) {
        setCurrentWorkspaceId(firstWorkspace.id);
        workspaceStorage.set(firstWorkspace.id);
      }
    }
  }, [isLoading, workspaces, currentWorkspaceId]);

  // Update current workspace if the stored workspace is no longer in the list
  useEffect(() => {
    if (
      !isLoading &&
      currentWorkspaceId !== null &&
      !workspaces.find((ws) => ws.id === currentWorkspaceId)
    ) {
      // Current workspace no longer exists, select first available
      if (workspaces.length > 0) {
        const firstWorkspace = workspaces[0];
        setCurrentWorkspaceId(firstWorkspace.id);
        workspaceStorage.set(firstWorkspace.id);
      } else {
        setCurrentWorkspaceId(null);
        workspaceStorage.remove();
      }
    }
  }, [isLoading, currentWorkspaceId, workspaces]);

  // Clear workspace when user logs out
  useEffect(() => {
    if (!isAuthenticated) {
      setCurrentWorkspaceId(null);
      workspaceStorage.remove();
    }
  }, [isAuthenticated]);

  const switchWorkspace = (workspaceId: number) => {
    const workspace = workspaces.find((ws) => ws.id === workspaceId);
    if (workspace) {
      setCurrentWorkspaceId(workspaceId);
      workspaceStorage.set(workspaceId);
    }
  };

  const refreshWorkspaces = () => {
    refetch();
  };

  return (
    <WorkspaceContext.Provider
      value={{
        currentWorkspace,
        workspaces,
        switchWorkspace,
        refreshWorkspaces,
        isLoading,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
};
