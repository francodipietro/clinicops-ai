import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import { z } from "zod";
import {
  ArrowDown,
  ArrowUp,
  CalendarClock,
  Minus,
  UsersRound,
  UserRound,
  Clock3,
  FlaskConical,
  SlidersHorizontal,
  ArrowRight,
} from "lucide-react";
import { request } from "./api";
import type { Language } from "./i18n";

const summary = z.object({
  count: z.number(),
  mean: z.number().nullable(),
  p05: z.number().nullable(),
  p95: z.number().nullable(),
});
const comparison = z.object({
  baseline: summary,
  alternative: summary,
  difference: summary,
});
const resultSchema = z.object({
  origin: z.literal("synthetic"),
  version: z.string(),
  config: z
    .object({
      seed: z.number(),
      start_date: z.string(),
      days: z.number(),
      replications: z.number(),
      qualified: z.boolean(),
      available: z.boolean(),
      appointments_mean: z.number(),
      walkins_mean: z.number(),
      no_show_probability: z.number(),
      peak_fraction: z.number(),
      peak_mean_seconds: z.number(),
      peak_sd_seconds: z.number(),
      registration_offset_sd_seconds: z.number(),
      service_min_seconds: z.number(),
      service_mode_seconds: z.number(),
      service_max_seconds: z.number(),
    })
    .passthrough(),
  history_start: z.string(),
  history_end_exclusive: z.string(),
  window_start: z.string(),
  window_end: z.string(),
  feasible: z.boolean(),
  metrics: z.object({
    appointments_count: comparison,
    appointments_median: comparison,
    appointments_p90: comparison,
    walkins_count: comparison,
    walkins_median: comparison,
    walkins_p90: comparison,
    completed: comparison,
    overtime_hours: comparison,
    utilization: comparison,
    administrative_hours_lost: comparison,
  }),
});
type Result = z.infer<typeof resultSchema>;
const copy = {
  es: {
    title: "Espera en laboratorio",
    intro:
      "Compará la capacidad habitual con un puesto adicional de toma durante dos horas.",
    seed: "Semilla",
    start: "Inicio del período",
    runs: "Simulaciones",
    qualified: "Persona administrativa capacitada para la toma",
    available: "Disponible durante las dos horas",
    run: "Comparar escenarios",
    configure: "Configurá la comparación",
    configureHint: "Elegí las condiciones para el escenario simulado.",
    staffConditions: "Condiciones del personal reasignado",
    contextLabel: "ANTES DE COMENZAR",
    loading: "Simulando escenarios…",
    error:
      "No se pudo calcular la comparación. Revisá los datos y la conexión con la API.",
    warning:
      "Datos sintéticos. El puesto y el equipamiento se suponen disponibles; no se estiman demoras administrativas ni resultados reales.",
    baseline: "Capacidad habitual",
    alternative: "Puesto adicional",
    difference: "Diferencia",
    metric: "Indicador",
    results: "Resultados por período",
    summaryTitle: "En pocas palabras",
    summaryNote:
      "Simulación sintética · cambio medio de la mediana frente a la capacidad habitual",
    windowCard: "Puesto adicional",
    windowFeasible: "Factible bajo los supuestos del modelo",
    windowInfeasible: "No factible: revisar capacitación y disponibilidad",
    appointmentCard: "Con turno",
    walkinCard: "Sin turno",
    adminCard: "Tiempo administrativo",
    adminPeriod: "horas disponibles perdidas en el período simulado",
    lower: "Menor espera mediana",
    higher: "Mayor espera mediana",
    unchanged: "Espera mediana sin cambios",
    detailsLink: "Ver detalle, percentil 90 y variabilidad",
    window: "Franja seleccionada",
    history: "Historial utilizado (fin excluido)",
    feasible: "Escenario factible según los supuestos modelados",
    infeasible:
      "Escenario no factible: falta capacitación o disponibilidad durante toda la franja.",
    variability:
      "Media y rango empírico 5–95 % entre simulaciones; expresa variabilidad simulada, no un intervalo de confianza. n indica simulaciones con datos.",
    unavailable: "No disponible",
    provenance: "Configuración y procedencia",
    assumption:
      "Lunes a viernes, 08:00–16:00; dos puestos habituales. El personal habitual termina la cola después del cierre. La persona reasignada usa su franja de dos horas.",
    appointments_count: "Personas con turno",
    appointments_median: "Espera mediana con turno (min)",
    appointments_p90: "Espera p90 con turno (min)",
    walkins_count: "Personas sin turno",
    walkins_median: "Espera mediana sin turno (min)",
    walkins_p90: "Espera p90 sin turno (min)",
    completed: "Tomas completadas",
    overtime_hours: "Horas adicionales de toma",
    utilization: "Utilización de puestos (fracción)",
    administrative_hours_lost: "Horas administrativas disponibles perdidas",
    version: "Versión del modelo",
    days: "Días calendario",
    qualifiedValue: "Capacitación",
    availableValue: "Disponibilidad",
    yes: "Sí",
    no: "No",
    table: "Comparación de resultados",
    assumptionsDetail: "Supuestos de generación (valores por día hábil):",
    appointmentsMean: "turnos promedio",
    walkinsMean: "llegadas sin turno promedio",
    noShow: "ausencias simuladas",
    peakShare: "proporción en el pico",
    peakTime: "centro del pico (segundos desde medianoche)",
    peakSpread: "desviación del pico (segundos)",
    arrivalSpread: "desviación de llegada al turno (segundos)",
    duration: "duración mínima / típica / máxima de toma (segundos)",
    durationCaveat:
      "La simulación supone conocida la duración de cada toma para no iniciarla si excedería la franja de la persona reasignada; esto puede dejar el puesto ocioso.",
  },
  en: {
    title: "Laboratory waiting",
    intro:
      "Compare usual capacity with an additional collection position for two hours.",
    seed: "Seed",
    start: "Period start",
    runs: "Simulation runs",
    qualified: "Administrative staff member qualified for collection",
    available: "Available for the full two hours",
    run: "Compare scenarios",
    configure: "Set up your comparison",
    configureHint: "Choose the conditions for the simulated scenario.",
    staffConditions: "Reassigned staff conditions",
    contextLabel: "BEFORE YOU START",
    loading: "Simulating scenarios…",
    error:
      "The comparison could not be calculated. Check the inputs and API connection.",
    warning:
      "Synthetic data. The position and equipment are assumed available; administrative delays and real-world outcomes are not estimated.",
    baseline: "Usual capacity",
    alternative: "Additional position",
    difference: "Difference",
    metric: "Metric",
    results: "Results per period",
    summaryTitle: "At a glance",
    summaryNote:
      "Synthetic simulation · mean change in the median compared with usual capacity",
    windowCard: "Additional position",
    windowFeasible: "Feasible under the model assumptions",
    windowInfeasible: "Infeasible: check qualification and availability",
    appointmentCard: "With appointment",
    walkinCard: "Walk-in",
    adminCard: "Administrative time",
    adminPeriod: "available hours lost during the simulated period",
    lower: "Lower median wait",
    higher: "Higher median wait",
    unchanged: "No change in median wait",
    detailsLink: "See details, 90th percentile and variability",
    window: "Selected window",
    history: "History used (end excluded)",
    feasible: "Scenario feasible under the modeled assumptions",
    infeasible:
      "Scenario infeasible: full-window qualification or availability is missing.",
    variability:
      "Mean and empirical 5–95% range across simulations; this is simulation variability, not a confidence interval. n indicates runs with data.",
    unavailable: "Unavailable",
    provenance: "Configuration and provenance",
    assumption:
      "Monday–Friday, 08:00–16:00; two usual positions. Usual staff finish the queue after closing. Reassigned staff work the two-hour window.",
    appointments_count: "Appointment patients",
    appointments_median: "Median wait with appointment (min)",
    appointments_p90: "P90 wait with appointment (min)",
    walkins_count: "Walk-in patients",
    walkins_median: "Median walk-in wait (min)",
    walkins_p90: "P90 walk-in wait (min)",
    completed: "Completed collections",
    overtime_hours: "Collection staff overtime (hours)",
    utilization: "Position utilization (fraction)",
    administrative_hours_lost: "Administrative staff-hours lost",
    version: "Model version",
    days: "Calendar days",
    qualifiedValue: "Qualified",
    availableValue: "Available",
    yes: "Yes",
    no: "No",
    table: "Results comparison",
    assumptionsDetail: "Generation assumptions (values per working day):",
    appointmentsMean: "mean appointments",
    walkinsMean: "mean walk-in arrivals",
    noShow: "simulated no-shows",
    peakShare: "peak share",
    peakTime: "peak center (seconds after midnight)",
    peakSpread: "peak deviation (seconds)",
    arrivalSpread: "appointment arrival deviation (seconds)",
    duration: "minimum / typical / maximum collection duration (seconds)",
    durationCaveat:
      "The simulation assumes each collection duration is known so the reassigned staff member does not start work that would exceed the window; this can leave the position idle.",
  },
};
const metricKeys = [
  "appointments_count",
  "appointments_median",
  "appointments_p90",
  "walkins_count",
  "walkins_median",
  "walkins_p90",
  "completed",
  "overtime_hours",
  "utilization",
  "administrative_hours_lost",
] as const;

export function Laboratory({ lang }: { lang: Language }) {
  const t = copy[lang];
  const [seed, setSeed] = useState("42");
  const [start, setStart] = useState("2025-04-01");
  const [runs, setRuns] = useState("30");
  const [qualified, setQualified] = useState(true);
  const [available, setAvailable] = useState(true);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const controller = useRef<AbortController | null>(null);
  useEffect(() => () => controller.current?.abort(), []);
  const clear = () => {
    controller.current?.abort();
    setResult(null);
    setError(false);
    setLoading(false);
  };
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    clear();
    const active = new AbortController();
    controller.current = active;
    setLoading(true);
    try {
      const value = await request(
        "/laboratory/comparisons",
        resultSchema,
        active.signal,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            seed: Number(seed),
            start_date: start,
            days: 30,
            replications: Number(runs),
            qualified,
            available,
          }),
        },
      );
      if (!active.signal.aborted) setResult(value);
    } catch {
      if (!active.signal.aborted) setError(true);
    } finally {
      if (!active.signal.aborted) setLoading(false);
    }
  };
  const fmt = (n: number | null) =>
    n === null
      ? t.unavailable
      : new Intl.NumberFormat(lang === "es" ? "es-AR" : "en-US", {
          maximumFractionDigits: 2,
        }).format(n);
  const show = (s: z.infer<typeof summary>) =>
    s.mean === null
      ? t.unavailable
      : `${fmt(s.mean)} [${fmt(s.p05)}–${fmt(s.p95)}] (n=${s.count})`;
  const waitCard = (title: string, value: number | null, icon: ReactNode) => {
    const visible = result?.feasible ? value : null;
    const Icon =
      visible === null || visible === 0
        ? Minus
        : visible < 0
          ? ArrowDown
          : ArrowUp;
    const direction =
      visible === null
        ? t.unavailable
        : visible < 0
          ? t.lower
          : visible > 0
            ? t.higher
            : t.unchanged;
    const number =
      visible === null
        ? t.unavailable
        : visible !== 0 && Math.abs(visible) < 0.005
          ? `<${fmt(0.01)}`
          : fmt(Math.abs(visible));
    return (
      <article className="lab-insight-card">
        <div className="lab-insight-heading">
          <span>{title}</span>
          <span className="lab-insight-icon" aria-hidden="true">
            {icon}
          </span>
        </div>
        <strong className="lab-insight-value">
          {number}
          {visible !== null && <small> min</small>}
        </strong>
        <p>
          <Icon size={14} aria-hidden="true" /> {direction}
        </p>
      </article>
    );
  };
  return (
    <section className="panel lab-panel">
      <div className="lab-intro">
        <span className="lab-intro-icon" aria-hidden="true">
          <FlaskConical size={20} />
        </span>
        <div>
          <span className="lab-eyebrow">{t.contextLabel}</span>
          <h2>{t.title}</h2>
          <p>{t.intro}</p>
        </div>
      </div>
      <div className="lab-context">
        <p>{t.warning}</p>
        <p>{t.assumption}</p>
      </div>
      <div className="lab-setup">
        <div className="lab-setup-heading">
          <div>
            <h3>{t.configure}</h3>
            <p>{t.configureHint}</p>
          </div>
          <SlidersHorizontal size={19} aria-hidden="true" />
        </div>
        <form onSubmit={submit} className="lab-controls">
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
            <legend>{t.staffConditions}</legend>
            <label>
              <input
                type="checkbox"
                checked={qualified}
                onChange={(e) => {
                  clear();
                  setQualified(e.target.checked);
                }}
              />{" "}
              {t.qualified}
            </label>
            <label>
              <input
                type="checkbox"
                checked={available}
                onChange={(e) => {
                  clear();
                  setAvailable(e.target.checked);
                }}
              />{" "}
              {t.available}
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
            aria-labelledby="lab-insights-title"
          >
            <div className="lab-insights-top">
              <div>
                <h3 id="lab-insights-title">{t.summaryTitle}</h3>
                <p>{t.summaryNote}</p>
              </div>
              <a href="#lab-details">{t.detailsLink}</a>
            </div>
            <div className="lab-insights-grid">
              <article className="lab-insight-card">
                <div className="lab-insight-heading">
                  <span>{t.windowCard}</span>
                  <span className="lab-insight-icon" aria-hidden="true">
                    <CalendarClock size={18} />
                  </span>
                </div>
                <strong className="lab-insight-value">
                  {result.window_start}–{result.window_end}
                </strong>
                <p>{result.feasible ? t.windowFeasible : t.windowInfeasible}</p>
              </article>
              {waitCard(
                t.appointmentCard,
                result.metrics.appointments_median.difference.mean,
                <UserRound size={18} />,
              )}
              {waitCard(
                t.walkinCard,
                result.metrics.walkins_median.difference.mean,
                <UsersRound size={18} />,
              )}
              <article className="lab-insight-card">
                <div className="lab-insight-heading">
                  <span>{t.adminCard}</span>
                  <span className="lab-insight-icon" aria-hidden="true">
                    <Clock3 size={18} />
                  </span>
                </div>
                <strong className="lab-insight-value">
                  {result.feasible
                    ? fmt(
                        result.metrics.administrative_hours_lost.alternative
                          .mean,
                      )
                    : t.unavailable}
                </strong>
                <p>{t.adminPeriod}</p>
              </article>
            </div>
          </section>
          <div className="lab-detail-section">
            <h3 id="lab-details">{t.results}</h3>
            <p>
              {t.window}:{" "}
              <strong>
                {result.window_start}–{result.window_end}
              </strong>{" "}
              · {t.history}: {result.history_start}–
              {result.history_end_exclusive}
            </p>
            <p role="status">{result.feasible ? t.feasible : t.infeasible}</p>
            <p>{t.variability}</p>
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
                  {metricKeys.map((key) => (
                    <tr key={key}>
                      <th scope="row">{t[key]}</th>
                      <td>{show(result.metrics[key].baseline)}</td>
                      <td>{show(result.metrics[key].alternative)}</td>
                      <td>{show(result.metrics[key].difference)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h3>{t.provenance}</h3>
            <p>
              {t.version}: {result.version} · {t.seed}: {result.config.seed} ·{" "}
              {t.start}: {result.config.start_date} · {t.days}:{" "}
              {result.config.days} · {t.runs}: {result.config.replications} ·{" "}
              {t.qualifiedValue}: {result.config.qualified ? t.yes : t.no} ·{" "}
              {t.availableValue}: {result.config.available ? t.yes : t.no}
            </p>
            <p>
              {t.assumptionsDetail} {t.appointmentsMean}:{" "}
              {result.config.appointments_mean} · {t.walkinsMean}:{" "}
              {result.config.walkins_mean} · {t.noShow}:{" "}
              {fmt(result.config.no_show_probability * 100)}% · {t.peakShare}:{" "}
              {fmt(result.config.peak_fraction * 100)}% · {t.peakTime}:{" "}
              {result.config.peak_mean_seconds} · {t.peakSpread}:{" "}
              {result.config.peak_sd_seconds} · {t.arrivalSpread}:{" "}
              {result.config.registration_offset_sd_seconds} · {t.duration}:{" "}
              {result.config.service_min_seconds} /{" "}
              {result.config.service_mode_seconds} /{" "}
              {result.config.service_max_seconds}.
            </p>
            <p>{t.durationCaveat}</p>
          </div>
        </>
      )}
    </section>
  );
}
