/**
 * React Hook for Smart Nudges
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { smartNudgeApi, SmartNudge } from '@/api/learningAnalytics';
import { useAuth } from '@/contexts/AuthContext';

export function useSmartNudges() {
  const { isAuthenticated } = useAuth();
  const queryClient = useQueryClient();

  // Fetch active nudges
  const {
    data: nudgesData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['smart-nudges', 'active'],
    queryFn: () => smartNudgeApi.getActive(),
    enabled: isAuthenticated,
    refetchInterval: 5 * 60 * 1000, // Refetch every 5 minutes
    staleTime: 2 * 60 * 1000, // Consider stale after 2 minutes
  });

  // Generate new nudges
  const generateMutation = useMutation({
    mutationFn: smartNudgeApi.generate,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['smart-nudges'] });
    },
  });

  // Dismiss nudge
  const dismissMutation = useMutation({
    mutationFn: (nudgeId: number) => smartNudgeApi.dismiss(nudgeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['smart-nudges'] });
    },
  });

  // Action taken on nudge
  const actionTakenMutation = useMutation({
    mutationFn: (nudgeId: number) => smartNudgeApi.actionTaken(nudgeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['smart-nudges'] });
    },
  });

  const nudges = nudgesData?.data?.nudges || [];
  const count = nudgesData?.data?.count || 0;

  return {
    nudges,
    count,
    isLoading,
    error,
    refetch,
    generate: generateMutation.mutate,
    dismiss: dismissMutation.mutate,
    actionTaken: actionTakenMutation.mutate,
    isGenerating: generateMutation.isPending,
    isDismissing: dismissMutation.isPending,
  };
}

export function useStudySession() {
  const queryClient = useQueryClient();

  // Start session
  const startMutation = useMutation({
    mutationFn: smartNudgeApi.generate,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['study-sessions'] });
    },
  });

  // End session
  const endMutation = useMutation({
    mutationFn: smartNudgeApi.generate,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['study-sessions'] });
      queryClient.invalidateQueries({ queryKey: ['smart-nudges'] });
    },
  });

  return {
    startSession: startMutation.mutate,
    endSession: endMutation.mutate,
    isStarting: startMutation.isPending,
    isEnding: endMutation.isPending,
  };
}
