import { getAuth } from "@/lib/auth/server";

type Handlers = ReturnType<ReturnType<typeof getAuth>["handler"]>;
type Context = Parameters<Handlers["GET"]>[1];

let handlers: Handlers | undefined;

// Resolved per request so the build never needs the auth env vars.
function forward(method: keyof Handlers) {
  return (request: Request, context: Context) => {
    handlers ??= getAuth().handler();
    return handlers[method](request, context);
  };
}

// Proxies every Neon Auth request (sign-in, sign-up, OAuth callbacks, session, JWT).
export const GET = forward("GET");
export const POST = forward("POST");
export const PUT = forward("PUT");
export const DELETE = forward("DELETE");
export const PATCH = forward("PATCH");
