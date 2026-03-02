import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock global fetch before importing api module
const mockFetch = vi.fn();
vi.stubGlobal("fetch", mockFetch);

// Set env var before import
vi.stubEnv("NEXT_PUBLIC_API_URL", "http://test:8000");

// Dynamic import so stubs are in place
const { api } = await import("../lib/api");

function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function emptyResponse(status = 204) {
  return new Response(null, { status });
}

beforeEach(() => {
  mockFetch.mockReset();
});

describe("api.calculator", () => {
  it("calls /api/calculator/adapt with POST", async () => {
    mockFetch.mockResolvedValueOnce(
      jsonResponse({ new_stitches: 110, new_rows: 56, target_width_cm: 50, target_length_cm: 20 })
    );

    const result = await api.calculator.adapt({
      orig_stitches: 100,
      orig_gauge: 20,
      my_gauge: 22,
      orig_rows: 50,
      orig_row_gauge: 28,
      my_row_gauge: 28,
      target_width_cm: 50,
      target_length_cm: 20,
    });

    expect(mockFetch).toHaveBeenCalledOnce();
    const [url, init] = mockFetch.mock.calls[0];
    expect(url).toBe("http://test:8000/api/calculator/adapt");
    expect(init.method).toBe("POST");
    expect(result.new_stitches).toBe(110);
  });
});

describe("api.yarns", () => {
  it("fetches brand list", async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse(["DROPS", "Sandnes"]));
    const brands = await api.yarns.brands();
    expect(brands).toEqual(["DROPS", "Sandnes"]);
  });

  it("fetches yarns filtered by brand", async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse([{ id: 1, name: "Alaska", brand: "DROPS" }]));
    await api.yarns.list("DROPS");
    const [url] = mockFetch.mock.calls[0];
    expect(url).toContain("brand=DROPS");
  });
});

describe("api.projects", () => {
  it("handles 204 No Content on delete", async () => {
    mockFetch.mockResolvedValueOnce(emptyResponse(204));
    const result = await api.projects.delete(1);
    expect(result).toBeUndefined();
  });

  it("throws on error response", async () => {
    mockFetch.mockResolvedValueOnce(
      new Response("Not found", { status: 404, statusText: "Not Found" })
    );
    await expect(api.projects.get(999)).rejects.toThrow("404");
  });
});
