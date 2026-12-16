import { auth } from "@/lib/auth/server";

// Signed-out visitors are sent to /login. This is an optimistic check for navigation;
// the API verifies the access token on every call.
export default auth.middleware({ loginUrl: "/login" });

export const config = {
  // Everything except static assets and image optimization.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|icon.svg|.*\.(?:svg|png|jpg|jpeg|gif|webp|ico)$).*)"],
};
