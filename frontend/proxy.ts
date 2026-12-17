import type { NextRequest } from "next/server";
import { getAuth } from "@/lib/auth/server";

type Middleware = ReturnType<ReturnType<typeof getAuth>["middleware"]>;

let middleware: Middleware | undefined;

// Signed-out visitors are sent to /login. This is an optimistic check for navigation;
// the API verifies the access token on every call.
export default function proxy(request: NextRequest) {
  middleware ??= getAuth().middleware({ loginUrl: "/login" });
  return middleware(request);
}

export const config = {
  // Everything except static assets and image optimization.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|icon.svg|.*\.(?:svg|png|jpg|jpeg|gif|webp|ico)$).*)"],
};
