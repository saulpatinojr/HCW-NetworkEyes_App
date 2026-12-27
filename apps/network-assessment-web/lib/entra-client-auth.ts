import MicrosoftEntraID, { type MicrosoftEntraIDProfile } from "next-auth/providers/microsoft-entra-id";
import { customFetch } from "next-auth";
import type { OIDCUserConfig } from "next-auth/providers";

/** Returns a token of the container's managed identity that Entra accepts in place of a client secret. */
export type AssertionSource = () => Promise<string>;

type EntraEnv = Record<string, string | undefined>;

const ASSERTION_SCOPE = "api://AzureADTokenExchange/.default";
const ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer";

function managedIdentityAssertion(clientId: string): AssertionSource {
  return async () => {
    const { ManagedIdentityCredential } = await import("@azure/identity");
    // The credential caches the token until shortly before it expires.
    const token = await new ManagedIdentityCredential(clientId).getToken(ASSERTION_SCOPE);
    return token.token;
  };
}

/**
 * The Microsoft Entra ID provider. How the app proves who it is to Entra:
 * - `AZURE_AD_CLIENT_SECRET` set: with that secret;
 * - otherwise, `AZURE_CLIENT_ID` set: with a token of that managed identity, which the app registration must trust
 *   (a federated credential). Nothing is stored, nothing expires, and it works where the tenant forbids secrets.
 */
export function entraProvider(
  profile: OIDCUserConfig<MicrosoftEntraIDProfile>["profile"],
  env: EntraEnv = process.env,
  assertion?: AssertionSource,
) {
  const authority = `https://login.microsoftonline.com/${env.AZURE_AD_TENANT_ID}`;
  const config = {
    clientId: env.AZURE_AD_CLIENT_ID!,
    // next-auth v5 beta dropped tenantId as a standalone prop.
    // Pass the OIDC issuer URL directly; the provider appends
    // /.well-known/openid-configuration for discovery.
    issuer: `${authority}/v2.0`,
    profile,
  };
  const identity = env.AZURE_CLIENT_ID;
  if (env.AZURE_AD_CLIENT_SECRET || !identity) {
    return MicrosoftEntraID({ ...config, clientSecret: env.AZURE_AD_CLIENT_SECRET! });
  }

  const getAssertion = assertion ?? managedIdentityAssertion(identity);
  const provider = MicrosoftEntraID({ ...config, client: { token_endpoint_auth_method: "none" } });
  const providerFetch = provider[customFetch] ?? fetch;
  return {
    ...provider,
    // On the provider itself: Auth.js ignores a customFetch in the config of a provider that brings its own.
    [customFetch]: async (...args: Parameters<typeof fetch>) => {
      const [input, init] = args;
      const url = input instanceof Request ? input.url : String(input);
      // Only this tenant's token endpoint may ever receive the assertion.
      if (url === `${authority}/oauth2/v2.0/token` && init?.body instanceof URLSearchParams) {
        init.body.set("client_assertion_type", ASSERTION_TYPE);
        init.body.set("client_assertion", await getAssertion());
      }
      return providerFetch(...args);
    },
  };
}
