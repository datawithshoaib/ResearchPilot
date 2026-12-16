"use client";

import { createAuthClient } from "@neon/auth/next";

// Talks to the same-origin /api/auth proxy, so it takes no URL.
export const authClient = createAuthClient();

/** A short-lived Neon Auth JWT for the FastAPI backend, or null when signed out. */
export async function accessToken(): Promise<string | null> {
  const { data } = await authClient.token();
  return data?.token ?? null;
}
