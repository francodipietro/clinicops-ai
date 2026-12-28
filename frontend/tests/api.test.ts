import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError, datasetSchema, metricsSchema } from "../src/api";
import dataset from "./fixtures/dataset.json";
import metrics from "./fixtures/metrics.json";

afterEach(() => vi.unstubAllGlobals());

describe("spec003:R1,R3,R9 — API contract", () => {
  it("validates synthetic provenance and the full seed-42 metrics response", () => {
    expect(datasetSchema.parse(dataset).dataset.origin).toBe("synthetic");
    const parsed = metricsSchema.parse(metrics);
    expect(parsed.totals.booked).toBe(21207);
    expect(parsed.rows).toHaveLength(1564);
    expect(() =>
      metricsSchema.parse({
        ...metrics,
        totals: { ...metrics.totals, booked: "incorrect" },
      }),
    ).toThrow();
  });
  it("sends stable identifiers to the versioned API and rejects inconsistent dataset identity", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          ...metrics,
          dataset: { ...metrics.dataset, dataset_id: "other-dataset" },
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    const params = new URLSearchParams();
    params.append("specialty", "Cardiology");
    await expect(
      api.metrics(
        dataset.dataset.dataset_id,
        new AbortController().signal,
        params,
      ),
    ).rejects.toMatchObject({ code: "invalid_response" });
    expect(fetchMock.mock.calls[0][0]).toContain("specialty=Cardiology");
  });
  it("distinguishes dataset quota from network failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(
            JSON.stringify({ error: { code: "dataset_limit_reached" } }),
            { status: 409 },
          ),
        ),
    );
    await expect(api.dataset(42, new AbortController().signal)).rejects.toEqual(
      new ApiError("dataset_limit_reached"),
    );
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("network failed")),
    );
    await expect(
      api.dataset(42, new AbortController().signal),
    ).rejects.toMatchObject({ code: "api_unavailable" });
  });
});

describe("spec003:R1 — dataset provenance", () => {
  it("rejects a dataset returned for a different seed", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify(dataset), { status: 200 }),
        ),
    );
    await expect(
      api.dataset(43, new AbortController().signal),
    ).rejects.toMatchObject({ code: "invalid_response" });
  });
});
