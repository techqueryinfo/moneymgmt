"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveMember, createMember, fetchMemberSummary, fetchMembers } from "@/features/family/api";

export function useFamilyMembers(ws) {
  return useQuery({
    queryKey: ["family", ws],
    queryFn: () => fetchMembers(ws),
    enabled: !!ws,
  });
}

export function useCreateMember(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => createMember(ws, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["family", ws] }),
  });
}

export function useMemberSummary(ws, memberId) {
  return useQuery({
    queryKey: ["family-summary", ws, memberId],
    queryFn: () => fetchMemberSummary(ws, memberId),
    enabled: !!ws && !!memberId,
  });
}

export function useArchiveMember(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => archiveMember(ws, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["family", ws] }),
  });
}
