import { useEffect, useRef, useState, type FormEvent } from "react";
import { z } from "zod";
import {
  ArrowRight,
  CalendarClock,
  Clock3,
  FlaskConical,
  Truck,
  Activity,
} from "lucide-react";
import { request } from "./api";
import type { Language } from "./i18n";

const stat = z.object({
  count: z.number(),
  mean: z.number().nullable(),
  p05: z.number().nullable(),
  p95: z.number().nullable(),
});
const comparison = z.object({
  baseline: stat,
  alternative: stat,
  difference: stat,
});
const schema = z.object({
  origin: z.literal("synthetic"),
  version: z.string(),
  collection_version: z.string(),
  feasible: z.boolean(),
  cohort_end_exclusive: z.string(),
  followup_end_exclusive: z.string(),
  config: z.object({
    seed: z.number(),
    start_date: z.string(),
    days: z.number(),
    replications: z.number(),
    courier_available: z.boolean(),
    local_probability: z.number(),
    local_min_minutes: z.number(),
    local_mode_minutes: z.number(),
    local_max_minutes: z.number(),
    referred_min_hours: z.number(),
    referred_mode_hours: z.number(),
    referred_max_hours: z.number(),
    return_hours: z.number(),
    followup_days: z.number(),
    local_positions: z.number(),
  }),
  metrics: z.object({
    onsite_cohort: comparison,
    onsite_completed: comparison,
    onsite_censored: comparison,
    onsite_median: comparison,
    onsite_p90: comparison,
    onsite_queue: comparison,
    onsite_processing: comparison,
    referred_cohort: comparison,
    referred_completed: comparison,
    referred_censored: comparison,
    referred_median: comparison,
    referred_p90: comparison,
    referred_dispatch_wait: comparison,
    referred_processing: comparison,
    referred_return: comparison,
    dispatched: comparison,
    departures: comparison,
  }),
});
type Result = z.infer<typeof schema>;
const fields = [
  "onsite_cohort",
  "onsite_completed",
  "onsite_censored",
  "onsite_median",
  "onsite_p90",
  "onsite_queue",
  "onsite_processing",
  "referred_cohort",
  "referred_completed",
  "referred_censored",
  "referred_median",
  "referred_p90",
  "referred_dispatch_wait",
  "referred_processing",
  "referred_return",
  "dispatched",
  "departures",
] as const;
const copy = {
  es: {
    title: "Procesamiento y resultados",
    intro:
      "Identificá las etapas que suman tiempo y compará un retiro adicional de muestras derivadas.",
    eyebrow: "RESULTADOS DISPONIBLES EN EL CENTRO",
    warning:
      "Datos sintéticos. Disponibilidad en el centro no significa entrega ni lectura por pacientes o profesionales.",
    assumptions:
      "Dos puestos internos de lunes a viernes, 08:00–18:00. Retiros habituales a las 15:00; la alternativa suma uno a las 11:00. Sin feriados ni límite de capacidad de retiro.",
    configure: "Configurá la comparación",
    hint: "Elegí las condiciones del escenario simulado.",
    seed: "Semilla",
    start: "Inicio de la cohorte",
    days: "Días calendario",
    runs: "Simulaciones",
    courier: "Mensajero disponible para el retiro adicional",
    run: "Comparar retiros",
    loading: "Simulando procesamiento y retiros…",
    error:
      "No se pudo calcular la comparación. Revisá los datos y la conexión con la API.",
    summary: "En pocas palabras",
    note: "Simulación sintética · tiempo transcurrido, incluidas noches y fines de semana",
    onsiteCard: "Procesamiento interno",
    onsiteHint: "media de medianas habituales hasta disponibilidad",
    referredCard: "Análisis derivados",
    referredHint: "cambio medio de la mediana con retiro adicional",
    departuresCard: "Retiros con muestras",
    departuresHint: "cambio medio en retiros de la cohorte y seguimiento",
    statusCard: "Retiro adicional",
    feasible: "Factible bajo los supuestos del modelo",
    infeasible: "No factible: falta disponibilidad del mensajero",
    noData: "No disponible",
    hours: "h",
    fewer: "menos horas",
    more: "más horas",
    unchanged: "sin cambio",
    detailLink: "Ver etapas y variabilidad",
    details: "Detalle de la comparación",
    baseline: "Habitual",
    alternative: "Retiro adicional",
    difference: "Diferencia",
    metric: "Indicador",
    table: "Resultados de procesamiento",
    scrollHint: "Deslizá la tabla para ver ambos escenarios.",
    variability:
      "Media y rango empírico 5–95 % entre simulaciones; expresa variabilidad simulada, no un intervalo de confianza. n indica simulaciones con datos.",
    cohort: "Cohorte (fin excluido)",
    followup: "Seguimiento hasta (fin excluido)",
    provenance: "Configuración y límites",
    assumptionsMore:
      "Una muestra genera un análisis: 70 % interno y 30 % derivado. Se asume cola interna vacía al inicio; no se modelan costos, feriados, fallas ni validación clínica. El procesamiento externo se simula sin cola y el retorno demora dos horas transcurridas. El seguimiento posterior es de 14 días; los casos sin resultado se muestran como pendientes.",
    departuresNote:
      "Se cuentan retiros que llevan al menos una muestra de esta cohorte antes del fin del seguimiento; no representan todos los viajes de una flota.",
    durationDetail:
      "Supuestos de duración mínima / típica / máxima: procesamiento interno (minutos) y procesamiento externo (horas), respectivamente",
    version: "Versión del modelo",
    collectionVersion: "Versión de toma",
    availability: "Mensajero disponible",
    yes: "Sí",
    no: "No",
    onsite_cohort: "Internos · muestras en cohorte",
    onsite_completed: "Internos · resultados disponibles",
    onsite_censored: "Internos · pendientes al corte",
    onsite_median: "Internos · mediana (h)",
    onsite_p90: "Internos · p90 (h)",
    onsite_queue: "Internos · espera media de procesamiento (h)",
    onsite_processing: "Internos · procesamiento medio (h)",
    referred_cohort: "Derivados · muestras en cohorte",
    referred_completed: "Derivados · resultados disponibles",
    referred_censored: "Derivados · pendientes al corte",
    referred_median: "Derivados · mediana (h)",
    referred_p90: "Derivados · p90 (h)",
    referred_dispatch_wait: "Derivados · espera media de retiro (h)",
    referred_processing: "Derivados · procesamiento externo medio (h)",
    referred_return: "Derivados · retorno medio (h)",
    dispatched: "Muestras derivadas retiradas",
    departures: "Retiros con muestras de la cohorte",
  },
  en: {
    title: "Processing and results",
    intro:
      "Identify stages adding time and compare an additional pickup for referred samples.",
    eyebrow: "RESULTS AVAILABLE AT THE CENTER",
    warning:
      "Synthetic data. Availability at the center does not mean delivery to or reading by patients or professionals.",
    assumptions:
      "Two on-site positions, Monday–Friday 08:00–18:00. Usual pickup at 15:00; the alternative adds 11:00. No holidays or pickup capacity limits are modeled.",
    configure: "Set up the comparison",
    hint: "Choose conditions for the simulated scenario.",
    seed: "Seed",
    start: "Cohort start",
    days: "Calendar days",
    runs: "Simulations",
    courier: "Courier available for the additional pickup",
    run: "Compare pickups",
    loading: "Simulating processing and pickups…",
    error:
      "The comparison could not be calculated. Check the inputs and API connection.",
    summary: "At a glance",
    note: "Synthetic simulation · elapsed time, including nights and weekends",
    onsiteCard: "On-site processing",
    onsiteHint: "mean of usual medians until availability",
    referredCard: "Referred analyses",
    referredHint: "mean change in median with additional pickup",
    departuresCard: "Pickups with samples",
    departuresHint: "mean change in cohort pickups during follow-up",
    statusCard: "Additional pickup",
    feasible: "Feasible under modeled assumptions",
    infeasible: "Infeasible: courier is not available",
    noData: "Unavailable",
    hours: "h",
    fewer: "fewer hours",
    more: "more hours",
    unchanged: "no change",
    detailLink: "See stages and variability",
    details: "Comparison details",
    baseline: "Usual",
    alternative: "Additional pickup",
    difference: "Difference",
    metric: "Metric",
    table: "Processing results",
    scrollHint: "Scroll the table to see both scenarios.",
    variability:
      "Mean and empirical 5–95% range across simulations; this is simulated variability, not a confidence interval. n indicates runs with data.",
    cohort: "Cohort (end excluded)",
    followup: "Follow-up until (end excluded)",
    provenance: "Configuration and limitations",
    assumptionsMore:
      "One sample yields one analysis: 70% on site and 30% referred. The on-site queue starts empty; costs, holidays, failures and clinical validation are not modeled. External processing has no queue and result return takes two elapsed hours. Follow-up lasts 14 days; unavailable results are shown as pending.",
    departuresNote:
      "Pickups count those carrying at least one sample in this cohort before follow-up ends; they do not represent all fleet trips.",
    durationDetail:
      "Minimum / typical / maximum duration assumptions: on-site processing (minutes) and external processing (hours), respectively",
    version: "Model version",
    collectionVersion: "Collection version",
    availability: "Courier available",
    yes: "Yes",
    no: "No",
    onsite_cohort: "On site · cohort samples",
    onsite_completed: "On site · results available",
    onsite_censored: "On site · pending at cutoff",
    onsite_median: "On site · median (h)",
    onsite_p90: "On site · p90 (h)",
    onsite_queue: "On site · mean queue wait (h)",
    onsite_processing: "On site · mean processing (h)",
    referred_cohort: "Referred · cohort samples",
    referred_completed: "Referred · results available",
    referred_censored: "Referred · pending at cutoff",
    referred_median: "Referred · median (h)",
    referred_p90: "Referred · p90 (h)",
    referred_dispatch_wait: "Referred · mean pickup wait (h)",
    referred_processing: "Referred · mean external processing (h)",
    referred_return: "Referred · mean return (h)",
    dispatched: "Referred samples picked up",
    departures: "Pickups with cohort samples",
  },
};

export function Turnaround({ lang }: { lang: Language }) {
  const t = copy[lang];
  const [seed, setSeed] = useState("42"),
    [start, setStart] = useState("2025-04-01"),
    [days, setDays] = useState("30"),
    [runs, setRuns] = useState("30");
  const [courier, setCourier] = useState(true),
    [loading, setLoading] = useState(false),
    [error, setError] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => () => controller.current?.abort(), []);
  const clear = () => {
    controller.current?.abort();
    setResult(null);
    setLoading(false);
    setError(false);
  };
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    clear();
    const active = new AbortController();
    controller.current = active;
    setLoading(true);
    const payload = {
      seed: Number(seed),
      start_date: start,
      days: Number(days),
      replications: Number(runs),
      courier_available: courier,
    };
    try {
      const data = await request(
        "/laboratory/turnaround-comparisons",
        schema,
        active.signal,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
      );
      if (
        data.config.seed !== payload.seed ||
        data.config.start_date !== payload.start_date ||
        data.config.days !== payload.days ||
        data.config.replications !== payload.replications ||
        data.config.courier_available !== payload.courier_available
      )
        throw new Error("Invalid response provenance");
      if (!active.signal.aborted) setResult(data);
    } catch {
      if (!active.signal.aborted) setError(true);
    } finally {
      if (!active.signal.aborted) setLoading(false);
    }
  };
  const fmt = (n: number | null) =>
    n === null
      ? t.noData
      : new Intl.NumberFormat(lang === "es" ? "es-AR" : "en-US", {
          maximumFractionDigits: 2,
        }).format(n);
  const show = (s: z.infer<typeof stat>) =>
    s.mean === null
      ? t.noData
      : `${fmt(s.mean)} [${fmt(s.p05)}–${fmt(s.p95)}] (n=${s.count})`;
  const change = result?.feasible
    ? result.metrics.referred_median.difference.mean
    : null;
  const changeNumber =
    change === null
      ? t.noData
      : change !== 0 && Math.abs(change) < 0.005
        ? `<${fmt(0.01)}`
        : fmt(Math.abs(change));
  return (
    <section className="panel lab-panel">
      <div className="lab-intro">
        <span className="lab-intro-icon" aria-hidden="true">
          <FlaskConical size={20} />
        </span>
        <div>
          <span className="lab-eyebrow">{t.eyebrow}</span>
          <h2>{t.title}</h2>
          <p>{t.intro}</p>
        </div>
      </div>
      <div className="lab-context">
        <p>{t.warning}</p>
        <p>{t.assumptions}</p>
      </div>
      <div className="lab-setup">
        <div className="lab-setup-heading">
          <div>
            <h3>{t.configure}</h3>
            <p>{t.hint}</p>
          </div>
        </div>
        <form className="lab-controls" onSubmit={submit}>
          <label>
            {t.seed}
            <input
              type="number"
              min="0"
              max="2147483647"
              required
              value={seed}
              onChange={(e) => {
                clear();
                setSeed(e.target.value);
              }}
            />
          </label>
          <label>
            {t.start}
            <input
              type="date"
              min="1900-01-29"
              max="2099-12-01"
              required
              value={start}
              onChange={(e) => {
                clear();
                setStart(e.target.value);
              }}
            />
          </label>
          <label>
            {t.days}
            <input
              type="number"
              min="1"
              max="30"
              required
              value={days}
              onChange={(e) => {
                clear();
                setDays(e.target.value);
              }}
            />
          </label>
          <label>
            {t.runs}
            <input
              type="number"
              min="1"
              max="30"
              required
              value={runs}
              onChange={(e) => {
                clear();
                setRuns(e.target.value);
              }}
            />
          </label>
          <fieldset className="lab-staff-conditions">
            <legend>{t.statusCard}</legend>
            <label>
              <input
                type="checkbox"
                checked={courier}
                onChange={(e) => {
                  clear();
                  setCourier(e.target.checked);
                }}
              />
              {t.courier}
            </label>
          </fieldset>
          <button type="submit" disabled={loading}>
            {t.run}
            <ArrowRight size={16} aria-hidden="true" />
          </button>
        </form>
      </div>
      {loading && <p role="status">{t.loading}</p>}
      {error && <p role="alert">{t.error}</p>}
      {result && (
        <>
          <section
            className="lab-insights"
            aria-labelledby="turnaround-summary-title"
          >
            <div className="lab-insights-top">
              <div>
                <h3 id="turnaround-summary-title">{t.summary}</h3>
                <p>{t.note}</p>
              </div>
              <a href="#turnaround-details">{t.detailLink}</a>
            </div>
            <div className="lab-insights-grid">
              <article className="lab-insight-card">
                <div className="lab-insight-heading">
                  <span>{t.statusCard}</span>
                  <CalendarClock size={18} aria-hidden="true" />
                </div>
                <strong className="lab-insight-value">11:00</strong>
                <p>{result.feasible ? t.feasible : t.infeasible}</p>
              </article>
              <article className="lab-insight-card">
                <div className="lab-insight-heading">
                  <span>{t.onsiteCard}</span>
                  <Activity size={18} aria-hidden="true" />
                </div>
                <strong className="lab-insight-value">
                  {fmt(result.metrics.onsite_median.baseline.mean)}
                  {result.metrics.onsite_median.baseline.mean !== null && (
                    <small> {t.hours}</small>
                  )}
                </strong>
                <p>{t.onsiteHint}</p>
              </article>
              <article className="lab-insight-card">
                <div className="lab-insight-heading">
                  <span>{t.referredCard}</span>
                  <Clock3 size={18} aria-hidden="true" />
                </div>
                <strong className="lab-insight-value">
                  {changeNumber}
                  {change !== null && <small> {t.hours}</small>}
                </strong>
                <p>
                  {change === null
                    ? t.noData
                    : change < 0
                      ? t.fewer
                      : change > 0
                        ? t.more
                        : t.unchanged}{" "}
                  · {t.referredHint}
                </p>
              </article>
              <article className="lab-insight-card">
                <div className="lab-insight-heading">
                  <span>{t.departuresCard}</span>
                  <Truck size={18} aria-hidden="true" />
                </div>
                <strong className="lab-insight-value">
                  {result.feasible
                    ? fmt(result.metrics.departures.difference.mean)
                    : t.noData}
                </strong>
                <p>{t.departuresHint}</p>
              </article>
            </div>
          </section>
          <div className="lab-detail-section">
            <h3 id="turnaround-details">{t.details}</h3>
            <p role="status">{result.feasible ? t.feasible : t.infeasible}</p>
            <p>
              {t.cohort}: {result.config.start_date}–
              {result.cohort_end_exclusive} · {t.followup}:{" "}
              {result.followup_end_exclusive}
            </p>
            <p>{t.variability}</p>
            <p className="lab-table-hint">{t.scrollHint}</p>
            <div
              className="table-scroll"
              tabIndex={0}
              role="region"
              aria-label={t.table}
            >
              <table>
                <thead>
                  <tr>
                    <th scope="col">{t.metric}</th>
                    <th scope="col">{t.baseline}</th>
                    <th scope="col">{t.alternative}</th>
                    <th scope="col">{t.difference}</th>
                  </tr>
                </thead>
                <tbody>
                  {fields.map((key) => (
                    <tr key={key}>
                      <th scope="row">{t[key]}</th>
                      <td>{show(result.metrics[key].baseline)}</td>
                      <td>
                        {result.feasible
                          ? show(result.metrics[key].alternative)
                          : t.noData}
                      </td>
                      <td>
                        {result.feasible
                          ? show(result.metrics[key].difference)
                          : t.noData}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h3>{t.provenance}</h3>
            <p>
              {t.version}: {result.version} · {t.collectionVersion}:{" "}
              {result.collection_version} · {t.seed}: {result.config.seed} ·{" "}
              {t.days}: {result.config.days} · {t.runs}:{" "}
              {result.config.replications} · {t.availability}:{" "}
              {result.config.courier_available ? t.yes : t.no}
            </p>
            <p>{t.assumptionsMore}</p>
            <p>
              {t.durationDetail}: {result.config.local_min_minutes} /{" "}
              {result.config.local_mode_minutes} /{" "}
              {result.config.local_max_minutes} ·{" "}
              {result.config.referred_min_hours} /{" "}
              {result.config.referred_mode_hours} /{" "}
              {result.config.referred_max_hours}.
            </p>
            <p>{t.departuresNote}</p>
          </div>
        </>
      )}
    </section>
  );
}
