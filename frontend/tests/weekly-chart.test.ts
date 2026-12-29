import { describe, expect, it } from "vitest";
import { weeklyChartOptions } from "../src/WeeklyChart";
import type { WeeklyRow } from "../src/WeeklyForecast";

// spec006:R6 — chart uses API values and honors reduced-motion preference.
describe("weekly booking chart", () => {
  const rows: WeeklyRow[] = [
    {
      week_start: "2025-03-24",
      week_end: "2025-03-30",
      issue: "2025-03-17T00:00:00-03:00",
      specialty: "Cardiology",
      booked_at_issue: 40,
      observed: 70,
      baseline: 60,
      alternative: 68,
      prediction: 68,
      lower: 63,
      upper: 73,
      fallback: false,
      reason: null,
      interval_reason: null,
    },
    {
      week_start: "2025-03-31",
      week_end: "2025-04-06",
      issue: "2025-03-24T00:00:00-03:00",
      specialty: "Cardiology",
      booked_at_issue: 30,
      observed: 64,
      baseline: null,
      alternative: null,
      prediction: null,
      lower: null,
      upper: null,
      fallback: false,
      reason: "insufficient_history",
      interval_reason: null,
    },
  ];
  it("keeps test-week dates, observations, forecasts and missing values intact", () => {
    const result = weeklyChartOptions(rows, "es", false);
    expect(result.animation).toBe(true);
    expect(result.xAxis).toMatchObject({ data: ["2025-03-24", "2025-03-31"] });
    expect(result.series).toMatchObject([
      { name: "Observado", data: [70, 64] },
      { name: "Pronóstico", data: [68, null] },
    ]);
  });
  it("disables animation for reduced motion", () => {
    expect(weeklyChartOptions(rows, "en", true)).toMatchObject({
      animation: false,
      animationDuration: 0,
    });
  });
});
