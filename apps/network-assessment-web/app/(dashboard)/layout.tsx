import { auth, signOut } from "@/lib/auth";
import { redirect } from "next/navigation";
import Link from "next/link";
import { Places } from "@/components/ui/places";

export default async function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await auth();
  if (!session?.user) redirect("/auth/signin");

  const email = session.user.email ?? "";
  const isAdmin = session.user.role === "ADMIN";

  return (
    <div className="flex min-h-screen flex-col">
      {/* WAI-16: Skip-to-main-content — visible on focus, hidden otherwise */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[200] focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-navy-800 focus:shadow-lg focus:ring-2 focus:ring-teal-500 dark:focus:bg-navy-900 dark:focus:text-navy-100"
      >
        Skip to main content
      </a>

      <Places isAdmin={isAdmin} />

      <header>
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 pt-4 md:px-8 md:pt-6">
          <Link href="/dashboard" className="brand flex items-center gap-3">
            {/* eslint-disable-next-line @next/next/no-img-element -- a small SVG gains nothing from the image optimizer */}
            <img src="/logo.svg" alt="" className="size-10" width={40} height={40} />
            <span className="text-lg font-semibold tracking-tight">NetworkEyes</span>
            <span className="hidden whitespace-nowrap text-sm text-navy-500 sm:block">Cloud Network Assessment</span>
          </Link>

          <div className="flex min-w-0 items-center gap-3">
            <span className="hidden truncate text-sm text-navy-500 md:block">{email}</span>
            <form
              action={async () => {
                "use server";
                await signOut({ redirectTo: "/auth/signin" });
              }}
            >
              <button type="submit" className="btn-quiet">
                Sign out
              </button>
            </form>
          </div>
        </div>
      </header>

      {/* ── Page content ── */}
      {/* WAI-16: id="main-content" is the skip-link target */}
      <main id="main-content" className="mx-auto w-full max-w-[1200px] flex-1 px-4 pt-6 pb-12 md:px-8 md:pt-8 md:pb-16">
        {children}
      </main>
    </div>
  );
}
