import { describe, expect, it } from "vitest";
import { chartOptions } from "../src/Chart";

const rows = [
  { date: "2025-04-01", booked: 14, no_show: 2 },
  { date: "2025-04-02", booked: 19, no_show: 3 },
];

describe("spec003:R7,R8 — ECharts and reduced motion", () => {
  it("uses the exact API series and dates without domain calculations", () => {
    const options = chartOptions(rows, "es", false);
    expect(options.animation).toBe(true);
    expect(options.animationDuration).toBeGreaterThan(0);
    expect(options.xAxis).toMatchObject({ data: ["2025-04-01", "2025-04-02"] });
    expect(options.series).toMatchObject([
      { name: "Turnos", data: [14, 19] },
      { name: "Ausencias", data: [2, 3] },
    ]);
  });
  it("disables animation when reduced motion is preferred", () => {
    const options = chartOptions(rows, "en", true);
    expect(options.animation).toBe(false);
    expect(options.animationDuration).toBe(0);
    expect(options.series).toMatchObject([
      { name: "Bookings" },
      { name: "No-shows" },
    ]);
  });
});
