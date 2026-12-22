import { afterEach, describe, expect, it, vi } from "vitest";
import { apiUrl, request } from "./client";

describe("api client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("prefixes api routes and sends zhangzui header", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ ok: true }),
    });
    vi.stubGlobal("fetch", mockFetch);

    const data = await request<{ ok: boolean }>("/health");
    expect(data.ok).toBe(true);
    expect(apiUrl("/health")).toMatch(/api\/v1\/health$/);
    const [, init] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect((init.headers as Headers).get("X-Requested-With")).toBe("zhangzui");
  });
});
