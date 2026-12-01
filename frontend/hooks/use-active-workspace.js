"use client";

import { create } from "zustand";
import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { apiFetch } from "@/lib/api-client";

const useStore = create((set) => ({
  workspaceId: null,
  setWorkspaceId: (id) => set({ workspaceId: id }),
}));

export function useActiveWorkspace() {
  const workspaceId = useStore((s) => s.workspaceId);
  const setWorkspaceId = useStore((s) => s.setWorkspaceId);
  return { workspaceId, setWorkspaceId };
}

export function useEnsureWorkspace() {
  const { workspaceId, setWorkspaceId } = useActiveWorkspace();
  const { data, isLoading } = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => apiFetch("/api/v1/workspaces"),
  });

  useEffect(() => {
    if (!workspaceId && data && data.length > 0) {
      setWorkspaceId(data[0].id);
    }
  }, [workspaceId, data, setWorkspaceId]);

  return { workspaceId: workspaceId || data?.[0]?.id || null, isLoading };
}
