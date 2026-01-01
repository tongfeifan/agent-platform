import { createContext, useContext } from 'react';
import type { WorkspaceResponse } from '../api/management/types';

export interface WorkspaceContextType {
  currentWorkspace: WorkspaceResponse | null;
  workspaces: WorkspaceResponse[];
  switchWorkspace: (workspaceId: number) => void;
  refreshWorkspaces: () => void;
  isLoading: boolean;
}

export const WorkspaceContext = createContext<WorkspaceContextType | undefined>(undefined);

export const useWorkspace = () => {
  const context = useContext(WorkspaceContext);
  if (context === undefined) {
    throw new Error('useWorkspace must be used within a WorkspaceProvider');
  }
  return context;
};

