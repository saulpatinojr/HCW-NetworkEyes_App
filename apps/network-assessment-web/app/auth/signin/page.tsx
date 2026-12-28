import { signIn } from "@/lib/auth";

export default function SignInPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4">
      <div className="glass w-full max-w-sm p-8">
        {/* eslint-disable-next-line @next/next/no-img-element -- a small SVG gains nothing from the image optimizer */}
        <img src="/logo.svg" alt="Hybrid Cloud Works" className="mb-6 size-16" width={64} height={64} />

        <h1 className="mb-1 text-3xl font-semibold text-navy-800 dark:text-navy-50">
          Cloud Network Assessment
        </h1>
        <p className="mb-8 text-sm text-navy-400 dark:text-navy-200">
          Sign in with your Microsoft account to continue.
        </p>

        <form
          action={async () => {
            "use server";
            await signIn("microsoft-entra-id", { redirectTo: "/" });
          }}
        >
          <button type="submit" className="btn-teal w-full justify-center">
            <svg aria-hidden="true" focusable="false" className="h-4 w-4" viewBox="0 0 21 21" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect x="1"  y="1"  width="9" height="9" fill="#f25022" />
              <rect x="11" y="1"  width="9" height="9" fill="#7fba00" />
              <rect x="1"  y="11" width="9" height="9" fill="#00a4ef" />
              <rect x="11" y="11" width="9" height="9" fill="#ffb900" />
            </svg>
            Sign in with Microsoft
          </button>
        </form>
      </div>

      <p className="mt-6 text-xs text-navy-400 dark:text-navy-300">
        NetworkEyes, restricted access
      </p>
    </div>
  );
}
