// Runtime configuration (portal ADR-0113): the pipeline writes /config.json for each environment at deploy
// time from Terraform outputs, so one build serves dev and prod. Nothing in it is secret.

export interface PortalConfig {
  tenantId: string;
  clientId: string;
  apiScope: string;
  apiBaseUrl: string;
  tokenHeader: string;
  mockApi: boolean;
}

const GUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export class ConfigError extends Error {}

export function parseConfig(raw: unknown, hostname: string): PortalConfig {
  if (typeof raw !== "object" || raw === null) {
    throw new ConfigError("config.json is not an object");
  }
  const value = raw as Record<string, unknown>;
  const text = (key: string, fallback = ""): string => (typeof value[key] === "string" ? (value[key] as string) : fallback);
  const config: PortalConfig = {
    tenantId: text("tenantId"),
    clientId: text("clientId"),
    apiScope: text("apiScope"),
    apiBaseUrl: text("apiBaseUrl", "/api").replace(/\/+$/, ""),
    tokenHeader: text("tokenHeader", "X-Portal-Authorization"),
    mockApi: value.mockApi === true,
  };

  if (config.mockApi) {
    // The in-browser mock API (no sign-in) exists for local UI work only.
    if (hostname !== "localhost" && hostname !== "127.0.0.1") {
      throw new ConfigError("mockApi is only allowed on localhost");
    }
    return config;
  }
  if (!GUID.test(config.tenantId) || !GUID.test(config.clientId)) {
    throw new ConfigError("The portal is not configured: tenantId and clientId must be GUIDs");
  }
  if (!config.apiScope.startsWith(`api://${config.clientId}/`)) {
    throw new ConfigError("apiScope must be a scope of the portal app registration (api://<clientId>/access_as_user)");
  }
  if (!config.apiBaseUrl.startsWith("/")) {
    throw new ConfigError("apiBaseUrl must be a same-origin path such as /api");
  }
  return config;
}

export async function loadConfig(fetchFn: typeof fetch = fetch, hostname = window.location.hostname): Promise<PortalConfig> {
  const response = await fetchFn("/config.json", { cache: "no-store" });
  if (!response.ok) {
    throw new ConfigError(`config.json could not be loaded (HTTP ${response.status})`);
  }
  return parseConfig(await response.json(), hostname);
}
