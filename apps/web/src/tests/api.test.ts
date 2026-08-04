import { afterEach, describe, expect, it, vi } from "vitest";

import { apiFetch, ApiRequestError } from "@/lib/api";

describe("apiFetch", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns parsed JSON on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({ id: "1", name: "Test" }),
      }),
    );

    const result = await apiFetch<{ id: string; name: string }>("/organizations/1");
    expect(result).toEqual({ id: "1", name: "Test" });
  });

  it("returns undefined for 204 responses without parsing body", async () => {
    const jsonSpy = vi.fn();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 204,
        json: jsonSpy,
      }),
    );

    const result = await apiFetch("/organizations/1");
    expect(result).toBeUndefined();
    expect(jsonSpy).not.toHaveBeenCalled();
  });

  it("throws ApiRequestError with the backend's detail message on failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 403,
        json: async () => ({ detail: "You are not a member of this organization" }),
      }),
    );

    await expect(apiFetch("/organizations/1")).rejects.toMatchObject({
      status: 403,
      message: "You are not a member of this organization",
    });
  });

  it("attaches a bearer token header when provided", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({}) });
    vi.stubGlobal("fetch", fetchMock);

    await apiFetch("/auth/me", { token: "abc123" });

    const [, requestInit] = fetchMock.mock.calls[0];
    expect(requestInit.headers.Authorization).toBe("Bearer abc123");
  });

  it("is an instance of ApiRequestError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: false, status: 500, json: async () => ({ detail: "boom" }) }),
    );
    try {
      await apiFetch("/x");
      expect.fail("expected apiFetch to throw");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiRequestError);
    }
  });
});
