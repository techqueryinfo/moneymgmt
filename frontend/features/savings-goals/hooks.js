"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  completeGoal, createGoal, fetchContributions, fetchGoal, fetchGoals,
  recordContribution, reverseContribution, updateGoal,
} from "@/features/savings-goals/api";

export function useGoals(ws, status) {
  return useQuery({
    queryKey: ["savings-goals", ws, status],
    queryFn: () => fetchGoals(ws, status),
    enabled: !!ws,
  });
}

export function useGoal(ws, id) {
  return useQuery({
    queryKey: ["savings-goals", ws, id],
    queryFn: () => fetchGoal(ws, id),
    enabled: !!ws && !!id,
  });
}

function useInvalidatingGoals(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["savings-goals", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
      qc.invalidateQueries({ queryKey: ["net-worth", ws] });
    },
  });
}

export function useCreateGoal(ws) {
  return useInvalidatingGoals(ws, (body) => createGoal(ws, body));
}
export function useUpdateGoal(ws, id) {
  return useInvalidatingGoals(ws, (body) => updateGoal(ws, id, body));
}
export function useCompleteGoal(ws, id) {
  return useInvalidatingGoals(ws, () => completeGoal(ws, id));
}

export function useContributions(ws, id) {
  return useQuery({
    queryKey: ["savings-goals", ws, id, "contributions"],
    queryFn: () => fetchContributions(ws, id),
    enabled: !!ws && !!id,
  });
}
export function useRecordContribution(ws, id) {
  return useInvalidatingGoals(ws, (body) => recordContribution(ws, id, body));
}
export function useReverseContribution(ws, id) {
  return useInvalidatingGoals(ws, (cid) => reverseContribution(ws, id, cid));
}
