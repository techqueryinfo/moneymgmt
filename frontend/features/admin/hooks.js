"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  activateUser,
  deactivateUser,
  fetchAdminStats,
  fetchAdminUsers,
  fetchAdminWorkspaces,
  makeAdmin,
  removeAdmin,
  resetUserPassword,
} from "./api";

export function useAdminStats() {
  return useQuery({ queryKey: ["admin-stats"], queryFn: fetchAdminStats });
}

export function useAdminUsers(params = {}) {
  return useQuery({
    queryKey: ["admin-users", params],
    queryFn: () => fetchAdminUsers(params),
  });
}

export function useAdminWorkspaces(params = {}) {
  return useQuery({
    queryKey: ["admin-workspaces", params],
    queryFn: () => fetchAdminWorkspaces(params),
  });
}

function useUserMutation(fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin-users"] }),
  });
}

export const useActivateUser   = () => useUserMutation((id) => activateUser(id));
export const useDeactivateUser = () => useUserMutation((id) => deactivateUser(id));
export const useMakeAdmin      = () => useUserMutation((id) => makeAdmin(id));
export const useRemoveAdmin    = () => useUserMutation((id) => removeAdmin(id));
export const useResetPassword  = () =>
  useUserMutation(({ id, password }) => resetUserPassword(id, password));
