"use client";

import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo } from "react";

import { authClient } from "@/lib/auth/client";
import { STORAGE_KEYS } from "@/lib/config";

type User = { id: string; email: string; name?: string | null; image?: string | null };

type AuthContextValue = {
  user: User | null;
  loading: boolean;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

function clearLocalState() {
  try {
    Object.values(STORAGE_KEYS).forEach((key) => window.localStorage.removeItem(key));
  } catch {
    // Storage blocked: nothing to clear.
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { data, isPending } = authClient.useSession();
  const user: User | null = data?.user ?? null;
  const loading = isPending;
  const router = useRouter();

  // Another tab signed out, or the session expired: clear this browser's leftovers.
  useEffect(() => {
    if (!loading && !user) clearLocalState();
  }, [loading, user]);

  const signOut = useCallback(async () => {
    await authClient.signOut();
    clearLocalState();
    // The proxy also runs on client navigations, so it sees the cleared cookie.
    router.replace("/login");
    router.refresh();
  }, [router]);

  const value = useMemo(() => ({ user, loading, signOut }), [user, loading, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>");
  return context;
}

/** Display name and avatar from the Neon Auth user (Google fills these in). */
export function userProfile(user: User) {
  const name: string = user.name || user.email?.split("@")[0] || "Account";
  const avatarUrl: string | undefined = user.image ?? undefined;
  const initials = name
    .split(/[\s._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
  return { name, email: user.email ?? "", avatarUrl, initials: initials || "?" };
}
