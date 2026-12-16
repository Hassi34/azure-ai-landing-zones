import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { ApiClient } from "./api/client";
import { ApiContext, UserContext, type SignedInUser } from "./api/context";
import { MockApi } from "./api/mockApi";
import type { PortalApi } from "./api/types";
import { App } from "./App";
import { signIn } from "./auth";
import { loadConfig } from "./config";
import "./styles.css";

const root = createRoot(document.getElementById("root")!);

function render(api: PortalApi, user: SignedInUser): void {
  root.render(
    <StrictMode>
      <ApiContext.Provider value={api}>
        <UserContext.Provider value={user}>
          <BrowserRouter>
            <App />
          </BrowserRouter>
        </UserContext.Provider>
      </ApiContext.Provider>
    </StrictMode>,
  );
}

async function start(): Promise<void> {
  const config = await loadConfig();
  if (config.mockApi) {
    render(new MockApi(), { name: "Local developer", signOut: () => undefined, signInAgain: () => undefined });
    return;
  }
  const session = await signIn(config);
  if (session) {
    render(new ApiClient(config.apiBaseUrl, session.getToken, config.tokenHeader), session.user);
  }
}

start().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  root.render(
    <main className="page">
      <h1>Zava agent portal</h1>
      <p role="alert" className="error">
        The portal could not start: {message}
      </p>
    </main>,
  );
});
