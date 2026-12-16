// Entra sign-in with MSAL (portal ADR-0005, ADR-0113): redirect flow against app-portal-<env> in the Zava
// tenant only. Users who aren't assigned to the portal's enterprise application (Agent-Portal-Users) are
// refused by Entra itself. Tokens are cached in sessionStorage, which ends with the browser tab.

import { InteractionRequiredAuthError, PublicClientApplication, type AccountInfo } from "@azure/msal-browser";
import type { SignedInUser } from "./api/context";
import type { PortalConfig } from "./config";

export interface SignIn {
  user: SignedInUser;
  getToken: () => Promise<string>;
}

/** Returns null while the browser is being redirected to Entra. */
export async function signIn(config: PortalConfig): Promise<SignIn | null> {
  const origin = window.location.origin;
  const msal = new PublicClientApplication({
    auth: {
      clientId: config.clientId,
      authority: `https://login.microsoftonline.com/${config.tenantId}`,
      redirectUri: `${origin}/`,
      postLogoutRedirectUri: `${origin}/`,
    },
    cache: { cacheLocation: "sessionStorage" },
  });
  await msal.initialize();

  const scopes = [config.apiScope];
  const redirect = await msal.handleRedirectPromise();
  const account: AccountInfo | null = redirect?.account ?? msal.getActiveAccount() ?? msal.getAllAccounts()[0] ?? null;
  if (!account) {
    await msal.loginRedirect({ scopes });
    return null;
  }
  msal.setActiveAccount(account);

  const getToken = async (): Promise<string> => {
    try {
      return (await msal.acquireTokenSilent({ scopes, account })).accessToken;
    } catch (error) {
      if (error instanceof InteractionRequiredAuthError) {
        await msal.acquireTokenRedirect({ scopes, account });
      }
      throw error;
    }
  };

  return {
    getToken,
    user: {
      name: account.name ?? account.username,
      signOut: () => void msal.logoutRedirect({ account }),
      signInAgain: () => void msal.acquireTokenRedirect({ scopes, account, prompt: "login" }),
    },
  };
}
