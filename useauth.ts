import { useMutation, useQuery } from "@tanstack/react-query";
import { apiGet, apiPost } from "@/lib/api";
import { beginSession } from "@/lib/session";
import type { User, UserRole } from "@/types";

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput {
  full_name: string;
  email: string;
  password: string;
  role: UserRole;
}

export function dashboardPath(role: UserRole): string {
  return role === "interviewer" ? "/dashboard/interviewer" : "/dashboard/student";
}

async function fetchMe(): Promise<User | null> {
  try {
    return await apiGet<User>("/auth/me");
  } catch {
    // 401 (signed out) or the backend being unreachable — both mean "no session".
    // Pages gate on this instead of crashing.
    return null;
  }
}

export function useMe() {
  return useQuery({ queryKey: ["me"], queryFn: fetchMe, staleTime: 5 * 60_000, retry: false });
}

export function useLogin() {
  return useMutation({
    mutationFn: (input: LoginInput) => apiPost<User>("/auth/login", input),
    onSuccess: () => beginSession(), // wipes any previous account's cached state
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: (input: RegisterInput) => apiPost<User>("/auth/register", input),
    onSuccess: () => beginSession(),
  });
}
