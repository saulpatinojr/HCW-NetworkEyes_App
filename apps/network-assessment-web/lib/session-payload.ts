import type { UserRole } from "@prisma/client";
import type { Session } from "next-auth";

/** The parts of the stored user that the web app reads from a session. */
interface SessionUser {
  id: string;
  name?: string | null;
  email?: string | null;
  image?: string | null;
  role: UserRole;
}

/**
 * Builds the session that `auth()` and `GET /api/auth/session` return.
 *
 * With database sessions, Auth.js hands the session callback the stored rows as
 * they are, and whatever the callback returns is the response body. So this
 * names each field the app uses and copies nothing else. A column added to
 * `User` or `Session` later stays on the server unless it is listed here.
 */
export function sessionPayload(expires: Session["expires"], user: SessionUser): Session {
  return {
    expires,
    user: {
      id: user.id,
      name: user.name ?? null,
      email: user.email ?? null,
      image: user.image ?? null,
      role: user.role,
    },
  };
}
