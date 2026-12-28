import { useEffect, useRef, useState } from "react";
import { init, use as registerECharts, type ComposeOption } from "echarts/core";
import { LineChart, type LineSeriesOption } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  type GridComponentOption,
  type TooltipComponentOption,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { Metrics } from "./api";
import type { Language } from "./i18n";
import { messages } from "./i18n";

registerECharts([LineChart, GridComponent, TooltipComponent, CanvasRenderer]);

type Timeline = Metrics["timeline"];
type EChartsOption = ComposeOption<
  LineSeriesOption | GridComponentOption | TooltipComponentOption
>;
export function chartOptions(
  rows: Timeline,
  lang: Language,
  reduced: boolean,
): EChartsOption {
  const t = messages[lang];
  return {
    animation: !reduced,
    animationDuration: reduced ? 0 : 650,
    animationDurationUpdate: reduced ? 0 : 400,
    animationEasing: "cubicOut",
    color: ["#267b6c", "#c98564"],
    grid: { top: 18, left: 46, right: 18, bottom: 38 },
    tooltip: { trigger: "axis" },
    xAxis: {
      type: "category",
      data: rows.map((r) => r.date),
      boundaryGap: false,
      axisLine: { lineStyle: { color: "#dce5e0" } },
      axisLabel: { color: "#788b83", hideOverlap: true },
    },
    yAxis: {
      type: "value",
      minInterval: 1,
      splitLine: { lineStyle: { color: "#edf1ee" } },
      axisLabel: { color: "#788b83" },
    },
    series: [
      {
        type: "line",
        name: t.legendBookings,
        data: rows.map((r) => r.booked),
        showSymbol: false,
        smooth: false,
        lineStyle: { width: 2.5 },
        areaStyle: { opacity: 0.05 },
      },
      {
        type: "line",
        name: t.legendNoShows,
        data: rows.map((r) => r.no_show),
        showSymbol: false,
        smooth: false,
        lineStyle: { width: 2 },
      },
    ],
  };
}

export function Chart({ rows, lang }: { rows: Timeline; lang: Language }) {
  const ref = useRef<HTMLDivElement>(null);
  const [reduced, setReduced] = useState(
    () =>
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false,
  );
  const t = messages[lang];
  useEffect(() => {
    const media = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (!media) return;
    const update = () => setReduced(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  useEffect(() => {
    if (!ref.current) return;
    const element = ref.current;
    const chart = init(element);
    chart.setOption(chartOptions(rows, lang, reduced));
    let width = element.clientWidth;
    let height = element.clientHeight;
    const observer = new ResizeObserver(() => {
      if (width === element.clientWidth && height === element.clientHeight)
        return;
      width = element.clientWidth;
      height = element.clientHeight;
      chart.resize();
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [rows, lang, reduced]);
  return (
    <>
      <div className="chart-legend">
        <span>
          <i className="legend-dot green" />
          {t.legendBookings}
        </span>
        <span>
          <i className="legend-dot orange" />
          {t.legendNoShows}
        </span>
      </div>
      <div
        className="chart"
        ref={ref}
        role="img"
        aria-label={t.chartDescription}
        data-motion={reduced ? "reduced" : "animated"}
      />
      <details className="chart-data">
        <summary>{t.chartTable}</summary>
        <div
          className="table-scroll"
          tabIndex={0}
          role="region"
          aria-label={t.chartTable}
        >
          <table>
            <thead>
              <tr>
                <th scope="col">{t.date}</th>
                <th scope="col">{t.legendBookings}</th>
                <th scope="col">{t.legendNoShows}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.date}>
                  <td>{row.date}</td>
                  <td>{row.booked}</td>
                  <td>{row.no_show}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
