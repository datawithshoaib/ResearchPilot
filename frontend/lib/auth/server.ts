import { createNeonAuth } from "@neon/auth/next/server";

// One instance for the auth API proxy, route protection (proxy.ts) and server-side session reads.
export const auth = createNeonAuth({
  baseUrl: process.env.NEON_AUTH_BASE_URL!,
  cookies: { secret: process.env.NEON_AUTH_COOKIE_SECRET! },
});
