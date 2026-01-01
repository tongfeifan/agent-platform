import { useMemo } from 'react';

const getNextReleaseMajorMinor = (currentVersion: string | null | undefined): string => {
  if (!currentVersion) return '1.1';
  const match = currentVersion.match(/^(\d+)\.(\d+)\.(\d+)$/);
  if (!match) return '1.1';
  const major = parseInt(match[1], 10);
  const minor = parseInt(match[2], 10);
  return `${major}.${minor + 1}`;
};

export const usePublishVersionSuggestion = (
  currentVersion: string | null | undefined
) => {
  return useMemo(() => getNextReleaseMajorMinor(currentVersion), [currentVersion]);
};
