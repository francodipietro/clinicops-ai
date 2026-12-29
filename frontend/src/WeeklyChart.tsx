import { useEffect, useRef, useState } from "react";
import { init, use as register, type ComposeOption } from "echarts/core";
import { LineChart, type LineSeriesOption } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  type GridComponentOption,
  type TooltipComponentOption,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { WeeklyRow } from "./WeeklyForecast";
import type { Language } from "./i18n";

register([LineChart, GridComponent, TooltipComponent, CanvasRenderer]);
type Options = ComposeOption<
  LineSeriesOption | GridComponentOption | TooltipComponentOption
>;
export function weeklyChartOptions(
  rows: WeeklyRow[],
  lang: Language,
  reduced: boolean,
): Options {
  return {
    animation: !reduced,
    animationDuration: reduced ? 0 : 650,
    animationDurationUpdate: reduced ? 0 : 400,
    color: ["#267b6c", "#c98564"],
    grid: { top: 20, left: 48, right: 20, bottom: 42 },
    tooltip: { trigger: "axis" },
    xAxis: {
      type: "category",
      data: rows.map((r) => r.week_start),
      boundaryGap: false,
      axisLabel: { hideOverlap: true, color: "#526e5f" },
    },
    yAxis: {
      type: "value",
      minInterval: 1,
      axisLabel: { color: "#526e5f" },
      splitLine: { lineStyle: { color: "#edf1ee" } },
    },
    series: [
      {
        type: "line",
        name: lang === "es" ? "Observado" : "Observed",
        data: rows.map((r) => r.observed),
        showSymbol: true,
      },
      {
        type: "line",
        name: lang === "es" ? "Pronóstico" : "Forecast",
        data: rows.map((r) => r.prediction),
        showSymbol: true,
        connectNulls: false,
      },
    ],
  };
}
export function WeeklyChart({
  rows,
  lang,
}: {
  rows: WeeklyRow[];
  lang: Language;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [reduced, setReduced] = useState(
    () =>
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false,
  );
  useEffect(() => {
    const media = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (!media) return;
    const update = () => setReduced(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  useEffect(() => {
    if (!ref.current) return;
    const el = ref.current;
    const chart = init(el);
    chart.setOption(weeklyChartOptions(rows, lang, reduced));
    let w = el.clientWidth,
      h = el.clientHeight;
    const obs = new ResizeObserver(() => {
      if (w === el.clientWidth && h === el.clientHeight) return;
      w = el.clientWidth;
      h = el.clientHeight;
      chart.resize();
    });
    obs.observe(el);
    return () => {
      obs.disconnect();
      chart.dispose();
    };
  }, [rows, lang, reduced]);
  return (
    <div
      ref={ref}
      className="chart"
      role="img"
      aria-label={
        lang === "es"
          ? "Serie semanal de turnos observados y pronosticados; los mismos valores están en la tabla."
          : "Weekly observed and forecast bookings; the same values are in the table."
      }
      data-motion={reduced ? "reduced" : "animated"}
    />
  );
}
