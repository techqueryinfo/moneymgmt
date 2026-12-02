"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  addNav, closeFolio, createFolio, createSip,
  fetchFolio, fetchFolios, fetchNavHistory, fetchSips, fetchTransactions,
  recordTransaction, reverseTransaction, updateFolio, updateSip,
} from "@/features/mutual-funds/api";

export function useFolios(ws, params) {
  return useQuery({
    queryKey: ["mutual-funds", ws, params],
    queryFn: () => fetchFolios(ws, params),
    enabled: !!ws,
  });
}

export function useFolio(ws, id) {
  return useQuery({
    queryKey: ["mutual-funds", ws, id],
    queryFn: () => fetchFolio(ws, id),
    enabled: !!ws && !!id,
  });
}

function useInvalidatingMF(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["mutual-funds", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
      qc.invalidateQueries({ queryKey: ["net-worth", ws] });
    },
  });
}

export function useCreateFolio(ws) {
  return useInvalidatingMF(ws, (body) => createFolio(ws, body));
}
export function useUpdateFolio(ws, id) {
  return useInvalidatingMF(ws, (body) => updateFolio(ws, id, body));
}
export function useCloseFolio(ws, id) {
  return useInvalidatingMF(ws, () => closeFolio(ws, id));
}

export function useMFTransactions(ws, id) {
  return useQuery({
    queryKey: ["mutual-funds", ws, id, "transactions"],
    queryFn: () => fetchTransactions(ws, id),
    enabled: !!ws && !!id,
  });
}
export function useRecordTransaction(ws, id) {
  return useInvalidatingMF(ws, (body) => recordTransaction(ws, id, body));
}
export function useReverseTransaction(ws, id) {
  return useInvalidatingMF(ws, (tid) => reverseTransaction(ws, id, tid));
}

export function useNavHistory(ws, id) {
  return useQuery({
    queryKey: ["mutual-funds", ws, id, "nav"],
    queryFn: () => fetchNavHistory(ws, id),
    enabled: !!ws && !!id,
  });
}
export function useAddNav(ws, id) {
  return useInvalidatingMF(ws, (body) => addNav(ws, id, body));
}

export function useSips(ws, id) {
  return useQuery({
    queryKey: ["mutual-funds", ws, id, "sips"],
    queryFn: () => fetchSips(ws, id),
    enabled: !!ws && !!id,
  });
}
export function useCreateSip(ws, id) {
  return useInvalidatingMF(ws, (body) => createSip(ws, id, body));
}
export function useUpdateSip(ws, id) {
  return useInvalidatingMF(ws, ({ sid, ...body }) => updateSip(ws, id, sid, body));
}
