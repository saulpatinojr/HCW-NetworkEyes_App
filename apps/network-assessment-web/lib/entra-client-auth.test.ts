import { Auth, skipCSRFCheck, type AuthConfig } from "@auth/core";
import { afterEach, describe, expect, it, vi } from "vitest";
import { entraProvider } from "@/lib/entra-client-auth";

// next-auth loads Next.js server code that plain Node cannot; its customFetch is @auth/core's own.
vi.mock("next-auth", async () => ({ customFetch: (await import("@auth/core")).customFetch }));

const identity = vi.hoisted(() => ({ clientId: vi.fn(), scope: vi.fn() }));
vi.mock("@azure/identity", () => ({
  ManagedIdentityCredential: class {
    constructor(clientId: string) {
      identity.clientId(clientId);
    }
    async getToken(scope: string) {
      identity.scope(scope);
      return { token: "identity-token" };
    }
  },
}));

const TENANT = "00000000-0000-0000-0000-000000000002";
const AUTHORITY = `https://login.microsoftonline.com/${TENANT}`;
const IDENTITY = { AZURE_AD_TENANT_ID: TENANT, AZURE_AD_CLIENT_ID: "app-id", AZURE_CLIENT_ID: "identity-id" };

/** Runs a sign-in through the real Auth.js up to the token request, and returns every request that it sent. */
async function signIn(env: Record<string, string>, assertion?: () => Promise<string>, tokenEndpoint = `${AUTHORITY}/oauth2/v2.0/token`) {
  const sent: { url: string; body: string; authorization: string | null }[] = [];
  vi.stubGlobal("fetch", async (input: string | URL | Request, init?: RequestInit) => {
    const url = input instanceof Request ? input.url : String(input);
    sent.push({ url, body: String(init?.body ?? ""), authorization: new Headers(init?.headers).get("authorization") });
    if (url.endsWith("/.well-known/openid-configuration")) {
      return Response.json({
        issuer: `${AUTHORITY}/v2.0`,
        authorization_endpoint: `${AUTHORITY}/oauth2/v2.0/authorize`,
        token_endpoint: tokenEndpoint,
        userinfo_endpoint: "https://graph.microsoft.com/oidc/userinfo",
      });
    }
    return Response.json({ error: "stop_here" }, { status: 400 });
  });
  const config: AuthConfig = {
    basePath: "/api/auth",
    trustHost: true,
    secret: crypto.randomUUID(),
    skipCSRFCheck: skipCSRFCheck as AuthConfig["skipCSRFCheck"],
    logger: { error: () => {} },
    providers: [entraProvider((profile) => ({ id: profile.sub, role: "ANALYST" }), env, assertion)],
  };
  const base = "http://localhost/api/auth";
  const start = await Auth(new Request(`${base}/signin/microsoft-entra-id`, { method: "POST" }), config);
  expect(start.headers.get("location")).toContain(`${AUTHORITY}/oauth2/v2.0/authorize`);
  const cookie = start.headers.getSetCookie().map((value) => value.split(";")[0]).join("; ");
  await Auth(new Request(`${base}/callback/microsoft-entra-id?code=one-time-code`, { headers: { cookie } }), config);
  const token = sent.filter((request) => request.url === tokenEndpoint);
  expect(token).toHaveLength(1);
  return { sent, token: { ...token[0], form: new URLSearchParams(token[0].body) } };
}

describe("entraProvider", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("signs in with the managed identity's token when there is no secret", async () => {
    const { sent, token } = await signIn(IDENTITY);
    expect(identity.clientId).toHaveBeenCalledWith("identity-id");
    expect(identity.scope).toHaveBeenCalledWith("api://AzureADTokenExchange/.default");
    expect(token.form.get("client_id")).toBe("app-id");
    expect(token.form.get("client_assertion")).toBe("identity-token");
    expect(token.form.get("client_assertion_type")).toBe("urn:ietf:params:oauth:client-assertion-type:jwt-bearer");
    expect(token.form.get("code_verifier")).toBeTruthy();
    expect(token.authorization).toBeNull();
    // The token goes to the token endpoint and nowhere else.
    expect(sent.filter((request) => request.body.includes("identity-token"))).toHaveLength(1);
  });

  it("never sends the token to another address", async () => {
    const { token } = await signIn(IDENTITY, undefined, "https://example.com/token");
    expect(token.form.has("client_assertion")).toBe(false);
  });

  it("uses the secret when one is set", async () => {
    const assertion = vi.fn(async () => "identity-token");
    const { token } = await signIn({ ...IDENTITY, AZURE_AD_CLIENT_SECRET: crypto.randomUUID() }, assertion);
    expect(token.authorization).toMatch(/^Basic /);
    expect(token.form.has("client_assertion")).toBe(false);
    expect(assertion).not.toHaveBeenCalled();
  });
});
