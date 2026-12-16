import { auth } from "@/lib/auth/server";

// Proxies every Neon Auth request (sign-in, sign-up, OAuth callbacks, session, JWT).
export const { GET, POST, PUT, DELETE, PATCH } = auth.handler();
