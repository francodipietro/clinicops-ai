import { lazy, Suspense, useEffect, useState } from "react";
import {
  Activity,
  CalendarDays,
  ClipboardList,
  UsersRound,
} from "lucide-react";
import { z } from "zod";
import { request } from "./api";
import { messages, type Language } from "./i18n";

const score = z.object({
  count: z.number(),
  mae: z.number().nullable(),
  signed_error: z.number().nullable(),
});
const row = z.object({
  week_start: z.string(),
  week_end: z.string(),
  issue: z.string(),
  specialty: z.string(),
  booked_at_issue: z.number(),
  observed: z.number(),
  baseline: z.number().nullable(),
  alternative: z.number().nullable(),
  prediction: z.number().nullable(),
  lower: z.number().nullable(),
  upper: z.number().nullable(),
  fallback: z.boolean(),
  reason: z.string().nullable(),
  interval_reason: z.string().nullable(),
});
const dataSchema = z.object({
  dataset: z.object({
    dataset_id: z.string(),
    origin: z.literal("synthetic"),
    generator_version: z.string(),
    config: z.object({ seed: z.number() }).passthrough(),
  }),
  model_version: z.string(),
  model_config: z
    .object({
      nominal_coverage: z.number(),
      train_target_end_inclusive: z.string(),
      calibration_target_start: z.string(),
      calibration_target_end_inclusive: z.string(),
      test_target_start: z.string(),
      test_target_end_inclusive: z.string(),
    })
    .passthrough(),
  selected_model: z.enum(["baseline", "alternative"]),
  selection_count: z.number(),
  selection_baseline_mae: z.number().nullable(),
  selection_alternative_mae: z.number().nullable(),
  rows: z.array(row),
  evaluation: z.array(
    z.object({
      specialty: z.string(),
      training_weeks: z.number(),
      calibration_weeks: z.number(),
      baseline: score,
      alternative: score,
      selected: score,
      interval_count: z.number(),
      coverage: z.number().nullable(),
      mean_width: z.number().nullable(),
    }),
  ),
});
export type WeeklyRow = z.infer<typeof row>;
type Data = z.infer<typeof dataSchema>;
const Chart = lazy(() =>
  import("./WeeklyChart").then((m) => ({ default: m.WeeklyChart })),
);
const text = {
  es: {
    title: "Pronóstico semanal de turnos",
    intro:
      "Estimación retrospectiva por especialidad para planificar la semana siguiente.",
    warning:
      "Datos sintéticos. Se pronostican turnos registrados, no la demanda total ni los pedidos sin turno. No se estima capacidad futura ni se recomienda contratación.",
    specialty: "Especialidad",
    week: "Semana pronosticada",
    issue: "Emitido el",
    known: "Reservados al emitir",
    prediction: "Turnos pronosticados",
    interval: "Intervalo estimado",
    model: "Modelo seleccionado",
    baseline: "Mediana histórica",
    alternative: "Modelo estadístico",
    fallback: "Se usa la línea de base por historial insuficiente del modelo.",
    unavailable: "No disponible",
    loading: "Calculando pronóstico semanal…",
    error:
      "No se pudo obtener el pronóstico semanal. Revisá la conexión e intentá nuevamente.",
    retry: "Volver a intentar",
    empty: "No hay semanas de evaluación disponibles para este conjunto.",
    synthetic: "ESTIMACIÓN SINTÉTICA",
    results: "Semana seleccionada",
    range: "Objetivo: lunes a domingo · corte: lunes anterior a las 00:00",
    targetDefinition:
      "El objetivo suma los turnos activos al mediodía del día anterior a cada cita.",
    trend: "Observado y pronosticado",
    trendNote:
      "Período de prueba retrospectivo · valores observados después del corte.",
    observed: "Observado",
    forecast: "Pronóstico",
    table: "Ver datos del gráfico",
    evaluation: "Evaluación del modelo",
    evalNote:
      "Período de prueba sintético; error absoluto medio y error con signo en turnos por semana.",
    method: "Método",
    samples: "Semanas",
    mae: "Error absoluto medio",
    signed: "Error con signo",
    selected: "Seleccionado",
    coverage: "Cobertura observada",
    width: "Ancho medio",
    nominal: "Cobertura nominal",
    calibration: "Semanas de calibración",
    training: "Semanas de entrenamiento",
    intervalCount: "Semanas con intervalo",
    limitations:
      "Los datos tienen horarios fijos y poca variación. La cobertura nominal no está garantizada. No hay evidencia de resultados reales.",
    provenance: "Procedencia",
    dataset: "Conjunto",
    generator: "Generador",
    version: "Versión del modelo",
    seed: "Semilla",
    split: "Períodos de evaluación (fechas incluidas)",
    trainEnd: "entrenamiento hasta",
    calPeriod: "calibración",
    testPeriod: "prueba",
    selectionSamples: "semanas de comparación en calibración",
    insufficient: "Historial insuficiente",
    intervalInsufficient: "Calibración insuficiente",
    fallbackValue: "Línea de base",
    history:
      "Los turnos reservados al corte son contexto del pronóstico; no deben sumarse a la estimación.",
    scroll: "Deslizá la tabla para ver los detalles.",
  },
  en: {
    title: "Weekly appointment forecast",
    intro: "Retrospective specialty estimates for planning the following week.",
    warning:
      "Synthetic data. This forecasts recorded bookings, not total demand or requests that could not be booked. Future capacity and hiring are not estimated.",
    specialty: "Specialty",
    week: "Forecast week",
    issue: "Issued at",
    known: "Booked at issue",
    prediction: "Forecast bookings",
    interval: "Estimated interval",
    model: "Selected model",
    baseline: "Historical median",
    alternative: "Statistical model",
    fallback:
      "The baseline is used because model training history is insufficient.",
    unavailable: "Unavailable",
    loading: "Calculating weekly forecast…",
    error:
      "The weekly forecast could not be loaded. Check the connection and try again.",
    retry: "Try again",
    empty: "No evaluation weeks are available for this dataset.",
    synthetic: "SYNTHETIC ESTIMATE",
    results: "Selected week",
    range: "Target: Monday–Sunday · issue: previous Monday at 00:00",
    targetDefinition:
      "The target sums bookings active at noon on the day before each appointment.",
    trend: "Observed and forecast",
    trendNote:
      "Retrospective test period · observations were known after the issue time.",
    observed: "Observed",
    forecast: "Forecast",
    table: "View chart data",
    evaluation: "Model evaluation",
    evalNote:
      "Synthetic test period; mean absolute and signed errors are bookings per week.",
    method: "Method",
    samples: "Weeks",
    mae: "Mean absolute error",
    signed: "Signed error",
    selected: "Selected",
    coverage: "Observed coverage",
    width: "Average width",
    nominal: "Nominal coverage",
    calibration: "Calibration weeks",
    training: "Training weeks",
    intervalCount: "Weeks with intervals",
    limitations:
      "The synthetic data uses fixed schedules and limited variation. Nominal coverage is not guaranteed. No real-world effectiveness is established.",
    provenance: "Provenance",
    dataset: "Dataset",
    generator: "Generator",
    version: "Model version",
    seed: "Seed",
    split: "Evaluation periods (inclusive dates)",
    trainEnd: "training through",
    calPeriod: "calibration",
    testPeriod: "test",
    selectionSamples: "calibration comparison weeks",
    insufficient: "Insufficient history",
    intervalInsufficient: "Insufficient calibration",
    fallbackValue: "Baseline",
    history:
      "Bookings known at issue provide context; do not add them to the estimate.",
    scroll: "Scroll the table to see details.",
  },
};
export function WeeklyForecast({
  datasetId,
  lang,
}: {
  datasetId: string;
  lang: Language;
}) {
  const t = text[lang];
  const [data, setData] = useState<Data | null>(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(false),
    [retry, setRetry] = useState(0),
    [specialty, setSpecialty] = useState(""),
    [week, setWeek] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    setError(false);
    setLoading(true);
    request(
      `/datasets/${encodeURIComponent(datasetId)}/weekly-booking-forecasts`,
      dataSchema,
      controller.signal,
    )
      .then((d) => {
        if (controller.signal.aborted) return;
        if (d.dataset.dataset_id !== datasetId)
          throw new Error("Unexpected dataset");
        setData(d);
        setSpecialty(d.rows[0]?.specialty || "");
        setWeek(d.rows[0]?.week_start || "");
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [datasetId, retry]);
  const fmt = (value: number | null) =>
    value === null
      ? t.unavailable
      : new Intl.NumberFormat(lang === "es" ? "es-AR" : "en-US", {
          maximumFractionDigits: 2,
        }).format(value);
  const pct = (value: number | null) =>
    value === null
      ? t.unavailable
      : new Intl.NumberFormat(lang === "es" ? "es-AR" : "en-US", {
          style: "percent",
          maximumFractionDigits: 1,
        }).format(value);
  const rows = data?.rows.filter((r) => r.specialty === specialty) || [];
  const selected = rows.find((r) => r.week_start === week);
  const scores = data?.evaluation.find((r) => r.specialty === specialty);
  const names = messages[lang].specialtiesMap;
  return (
    <section className="panel lab-panel weekly-panel">
      <div className="lab-intro">
        <span className="lab-intro-icon" aria-hidden="true">
          <CalendarDays size={20} />
        </span>
        <div>
          <span className="lab-eyebrow">{t.synthetic}</span>
          <h2>{t.title}</h2>
          <p>{t.intro}</p>
        </div>
      </div>
      <div className="lab-context">
        <p>{t.warning}</p>
        <p>{t.targetDefinition}</p>
        <p>{t.history}</p>
      </div>
      {loading && <p role="status">{t.loading}</p>}
      {error && (
        <div role="alert">
          <p>{t.error}</p>
          <button type="button" onClick={() => setRetry((n) => n + 1)}>
            {t.retry}
          </button>
        </div>
      )}
      {data && !data.rows.length && <p>{t.empty}</p>}
      {data && data.rows.length > 0 && (
        <>
          <div className="lab-setup">
            <div className="lab-setup-heading">
              <div>
                <h3>{t.results}</h3>
                <p>{t.range}</p>
              </div>
            </div>
            <div className="lab-controls weekly-controls">
              <label>
                {t.specialty}
                <select
                  value={specialty}
                  onChange={(e) => {
                    setSpecialty(e.target.value);
                  }}
                >
                  {[...new Set(data.rows.map((r) => r.specialty))].map((s) => (
                    <option key={s} value={s}>
                      {names[s] || s}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {t.week}
                <select value={week} onChange={(e) => setWeek(e.target.value)}>
                  {[...new Set(data.rows.map((r) => r.week_start))].map((w) => (
                    <option key={w} value={w}>
                      {w}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>
          {selected && (
            <>
              <section
                className="lab-insights"
                aria-labelledby="weekly-cards-title"
              >
                <div className="lab-insights-top">
                  <div>
                    <h3 id="weekly-cards-title">{t.results}</h3>
                    <p>
                      {t.synthetic} · {selected.week_start}–{selected.week_end}
                    </p>
                  </div>
                </div>
                <div className="lab-insights-grid">
                  <article className="lab-insight-card">
                    <div className="lab-insight-heading">
                      <span>{t.issue}</span>
                      <CalendarDays size={18} aria-hidden="true" />
                    </div>
                    <strong className="lab-insight-value weekly-issue">
                      {selected.issue.replace("T", " ")}
                    </strong>
                    <p>America/Argentina/Buenos_Aires</p>
                  </article>
                  <article className="lab-insight-card">
                    <div className="lab-insight-heading">
                      <span>{t.known}</span>
                      <ClipboardList size={18} aria-hidden="true" />
                    </div>
                    <strong className="lab-insight-value">
                      {fmt(selected.booked_at_issue)}
                    </strong>
                    <p>{t.history}</p>
                  </article>
                  <article className="lab-insight-card">
                    <div className="lab-insight-heading">
                      <span>{t.prediction}</span>
                      <UsersRound size={18} aria-hidden="true" />
                    </div>
                    <strong className="lab-insight-value">
                      {fmt(selected.prediction)}
                    </strong>
                    <p>
                      {selected.reason
                        ? t.insufficient
                        : selected.fallback
                          ? t.fallback
                          : t.synthetic}
                    </p>
                  </article>
                  <article className="lab-insight-card">
                    <div className="lab-insight-heading">
                      <span>{t.interval}</span>
                      <Activity size={18} aria-hidden="true" />
                    </div>
                    <strong className="lab-insight-value">
                      {selected.lower === null || selected.upper === null
                        ? t.unavailable
                        : `${fmt(selected.lower)}–${fmt(selected.upper)}`}
                    </strong>
                    <p>
                      {selected.prediction === null
                        ? t.insufficient
                        : selected.interval_reason
                          ? t.intervalInsufficient
                          : `${t.nominal}: ${pct(data.model_config.nominal_coverage)}`}
                    </p>
                  </article>
                </div>
              </section>
              <div className="lab-detail-section">
                <h3>{t.trend}</h3>
                <p>{t.trendNote}</p>
                <div className="chart-legend">
                  <span>
                    <i className="legend-dot green" />
                    {t.observed}
                  </span>
                  <span>
                    <i className="legend-dot orange" />
                    {t.forecast}
                  </span>
                </div>
                <Suspense fallback={<p role="status">{t.loading}</p>}>
                  <Chart rows={rows} lang={lang} />
                </Suspense>
                <details className="chart-data">
                  <summary>{t.table}</summary>
                  <div
                    className="table-scroll"
                    tabIndex={0}
                    role="region"
                    aria-label={t.table}
                  >
                    <table>
                      <thead>
                        <tr>
                          <th scope="col">{t.week}</th>
                          <th scope="col">{t.observed}</th>
                          <th scope="col">{t.forecast}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((r) => (
                          <tr key={r.week_start}>
                            <th scope="row">{r.week_start}</th>
                            <td>{fmt(r.observed)}</td>
                            <td>{fmt(r.prediction)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </details>
                {scores && (
                  <>
                    <h3>{t.evaluation}</h3>
                    <p>{t.evalNote}</p>
                    <p>
                      {t.model}:{" "}
                      {data.selected_model === "baseline"
                        ? t.baseline
                        : t.alternative}{" "}
                      · {t.training}: {scores.training_weeks} · {t.calibration}:{" "}
                      {scores.calibration_weeks}
                    </p>
                    <p>
                      {t.nominal}: {pct(data.model_config.nominal_coverage)} ·{" "}
                      {t.coverage}: {pct(scores.coverage)} · {t.width}:{" "}
                      {fmt(scores.mean_width)} · {t.intervalCount}:{" "}
                      {scores.interval_count}
                    </p>
                    <div
                      className="table-scroll"
                      tabIndex={0}
                      role="region"
                      aria-label={t.evaluation}
                    >
                      <table>
                        <thead>
                          <tr>
                            <th scope="col">{t.method}</th>
                            <th scope="col">{t.samples}</th>
                            <th scope="col">{t.mae}</th>
                            <th scope="col">{t.signed}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(
                            [
                              [t.baseline, scores.baseline],
                              [t.alternative, scores.alternative],
                              [t.selected, scores.selected],
                            ] as const
                          ).map(([name, s]) => (
                            <tr key={name}>
                              <th scope="row">{name}</th>
                              <td>{s.count}</td>
                              <td>{fmt(s.mae)}</td>
                              <td>{fmt(s.signed_error)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
                <h3>{t.provenance}</h3>
                <p>
                  {t.dataset}: {data.dataset.dataset_id} · {t.generator}:{" "}
                  {data.dataset.generator_version} · {t.version}:{" "}
                  {data.model_version} · {t.seed}: {data.dataset.config.seed}
                </p>
                <p>{t.limitations}</p>
                <p>
                  {t.split}: {t.trainEnd}{" "}
                  {data.model_config.train_target_end_inclusive} · {t.calPeriod}{" "}
                  {data.model_config.calibration_target_start}–
                  {data.model_config.calibration_target_end_inclusive} ·{" "}
                  {t.testPeriod} {data.model_config.test_target_start}–
                  {data.model_config.test_target_end_inclusive} ·{" "}
                  {t.selectionSamples}: {data.selection_count}.
                </p>
                <p className="lab-table-hint">{t.scroll}</p>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
