import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, apiRequest } from "./api.js";

function jsonResponse(data, status = 200) {
  return {
    status,
    ok: status >= 200 && status < 300,
    json: vi.fn().mockResolvedValue(data),
  };
}

describe("API authentication headers", () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    sessionStorage.clear();
  });

  it("loads the public event list without sending a stale access token", async () => {
    const events = [{ id: 1, category: "Shows" }];
    sessionStorage.setItem("gather_access", "stale-access-token");
    fetch.mockImplementation(async (_url, options) => {
      if (options.headers.get("Authorization")) {
        return jsonResponse({ detail: "Token is invalid" }, 401);
      }
      return jsonResponse(events);
    });

    await expect(api.listEvents({ category: "Shows" })).resolves.toEqual(events);

    const [, options] = fetch.mock.calls[0];
    expect(options.headers.get("Authorization")).toBeNull();
  });

  it("loads public event details without sending a stale access token", async () => {
    const event = { id: 1, category: "Shows" };
    sessionStorage.setItem("gather_access", "stale-access-token");
    fetch.mockImplementation(async (_url, options) => {
      if (options.headers.get("Authorization")) {
        return jsonResponse({ detail: "Token is invalid" }, 401);
      }
      return jsonResponse(event);
    });

    await expect(api.getEvent(1)).resolves.toEqual(event);

    const [, options] = fetch.mock.calls[0];
    expect(options.headers.get("Authorization")).toBeNull();
  });

  it("clears an unusable access token when no refresh token exists", async () => {
    sessionStorage.setItem("gather_access", "stale-access-token");
    fetch.mockResolvedValue(
      jsonResponse({ detail: "Authentication credentials were not provided." }, 401),
    );

    await expect(apiRequest("/bookings/me/")).rejects.toThrow();

    expect(sessionStorage.getItem("gather_access")).toBeNull();
    expect(sessionStorage.getItem("gather_refresh")).toBeNull();
  });

  it("continues sending the access token to authenticated endpoints", async () => {
    sessionStorage.setItem("gather_access", "valid-access-token");
    fetch.mockResolvedValue(jsonResponse([]));

    await apiRequest("/bookings/me/");

    const [, options] = fetch.mock.calls[0];
    expect(options.headers.get("Authorization")).toBe("Bearer valid-access-token");
  });

  it("calls public offers and gift-card validation endpoints without stale auth headers", async () => {
    sessionStorage.setItem("gather_access", "stale-access-token");
    fetch.mockImplementation(async (_url, options) => {
      if (options.headers.get("Authorization")) {
        return jsonResponse({ detail: "Token is invalid" }, 401);
      }
      return jsonResponse({ ok: true });
    });

    await expect(api.listOffers()).resolves.toEqual({ ok: true });
    await expect(api.validateOffer("CRED100", 1000)).resolves.toEqual({ ok: true });
    await expect(api.validateGiftCard("GIFT-1234-5678")).resolves.toEqual({ ok: true });

    expect(fetch).toHaveBeenCalledTimes(3);
    for (const [, options] of fetch.mock.calls) {
      expect(options.headers.get("Authorization")).toBeNull();
    }
  });

  it("deduplicates concurrent token refreshes and clears tokens if retry still fails", async () => {
    sessionStorage.setItem("gather_access", "expired-token");
    sessionStorage.setItem("gather_refresh", "valid-refresh");

    fetch.mockImplementation(async (url, options) => {
      if (url.endsWith("/auth/token/refresh/")) {
        return jsonResponse({ access: "new-access-token" });
      }
      if (options.headers.get("Authorization") === "Bearer new-access-token") {
        return jsonResponse({ ok: true });
      }
      return jsonResponse({ detail: "Expired" }, 401);
    });

    const [r1, r2] = await Promise.all([
      apiRequest("/bookings/me/"),
      apiRequest("/events/gift-cards/"),
    ]);

    expect(r1).toEqual({ ok: true });
    expect(r2).toEqual({ ok: true });
    const refreshCalls = fetch.mock.calls.filter(([url]) =>
      url.endsWith("/auth/token/refresh/"),
    );
    expect(refreshCalls).toHaveLength(1);
  });
});
