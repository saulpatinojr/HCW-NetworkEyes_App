import NextAuth from "next-auth";
import { PrismaAdapter } from "@auth/prisma-adapter";
import { entraProvider } from "@/lib/entra-client-auth";
import { prisma } from "@/lib/prisma";
import { sessionPayload } from "@/lib/session-payload";
import { UserRole } from "@prisma/client";

export const { handlers, auth, signIn, signOut } = NextAuth({
  // Required when running behind a reverse proxy (Azure Front Door / Container Apps).
  // Auth.js v5 rejects requests from untrusted hosts without this.
  trustHost: true,
  useSecureCookies: process.env.NEXTAUTH_URL?.startsWith("https://") ?? false,
  logger: {
    error(error) {
      // Auth.js error subclasses carry a `type` discriminant that isn't on the
      // base Error type; read it through an unknown-narrowed accessor rather
      // than an `any` cast to keep this type-safe.
      const type = (error as { type?: unknown }).type;
      console.error("[auth][error]", error.name, error.message, JSON.stringify({ cause: error.cause, type }))
    },
    warn(code) {
      console.warn("[auth][warn]", code)
    },
  },
  adapter: PrismaAdapter(prisma),
  providers: [
    // Entra ID does not always populate the `email` claim — admin and
    // service accounts often only have `preferred_username` (the UPN).
    // PrismaAdapter requires a non-null email to create the User row, so
    // we fall back to preferred_username (always non-null for org accounts).
    entraProvider((profile) => ({
      id: profile.sub,
      name: profile.name ?? profile.preferred_username,
      email: profile.email ?? profile.preferred_username,
      image: null,
      // Default role for new users. Existing users retain their DB role.
      role: UserRole.ANALYST,
    })),
  ],
  callbacks: {
    // Return only the fields the app reads. Auth.js passes the stored session and
    // user rows in, and what comes back is what the browser can fetch.
    async session({ session, user }) {
      return sessionPayload(session.expires, user);
    },
  },
  pages: {
    signIn: "/auth/signin",
    error: "/auth/error",
  },
});
