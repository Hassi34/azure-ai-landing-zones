import { describe, expect, it, vi } from "vitest";
import { ConfigError, loadConfig, parseConfig } from "./config";

const tenantId = "11111111-1111-1111-1111-111111111111";
const clientId = "22222222-2222-2222-2222-222222222222";
const valid = { tenantId, clientId, apiScope: `api://${clientId}/access_as_user`, apiBaseUrl: "/api/" };

describe("parseConfig", () => {
  it("accepts a deployed configuration and fills defaults", () => {
    expect(parseConfig(valid, "stapp.azurestaticapps.net")).toEqual({
      ...valid,
      apiBaseUrl: "/api",
      tokenHeader: "X-Portal-Authorization",
      mockApi: false,
    });
  });

  it.each([
    [{ ...valid, tenantId: "" }, "not configured"],
    [{ ...valid, clientId: "not-a-guid" }, "not configured"],
    [{ ...valid, apiScope: "api://someone-else/access_as_user" }, "apiScope"],
    [{ ...valid, apiBaseUrl: "https://elsewhere.example/api" }, "same-origin"],
  ])("rejects %j", (raw, message) => {
    expect(() => parseConfig(raw, "stapp.azurestaticapps.net")).toThrow(message);
  });

  it("allows the mock API on localhost only", () => {
    expect(parseConfig({ mockApi: true }, "localhost").mockApi).toBe(true);
    expect(() => parseConfig({ mockApi: true }, "stapp.azurestaticapps.net")).toThrow(ConfigError);
  });

  it("rejects non-objects", () => {
    expect(() => parseConfig(null, "localhost")).toThrow("not an object");
  });
});

describe("loadConfig", () => {
  it("fetches /config.json without caching", async () => {
    const fetchFn = vi.fn(async () => new Response(JSON.stringify(valid), { status: 200 }));
    await expect(loadConfig(fetchFn, "host")).resolves.toMatchObject({ clientId });
    expect(fetchFn).toHaveBeenCalledWith("/config.json", { cache: "no-store" });
  });

  it("reports a missing file", async () => {
    const fetchFn = vi.fn(async () => new Response("", { status: 404 }));
    await expect(loadConfig(fetchFn, "host")).rejects.toThrow("HTTP 404");
  });
});
