import {
  lazy,
  Suspense,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  Activity,
  CalendarDays,
  CalendarRange,
  Check,
  ChevronDown,
  CircleHelp,
  Clock3,
  Database,
  FlaskConical,
  LayoutDashboard,
  MoreHorizontal,
  SlidersHorizontal,
  Sparkles,
  UsersRound,
} from "lucide-react";
import {
  api,
  ApiError,
  type Dataset,
  type Evaluation,
  type Forecast,
  type Metrics,
} from "./api";
const Chart = lazy(() =>
  import("./Chart").then((module) => ({ default: module.Chart })),
);
import { messages, type Language } from "./i18n";
import { resolveLanguage } from "./preferences";
import { Laboratory } from "./Laboratory";
import { Turnaround } from "./Turnaround";
import { WeeklyForecast } from "./WeeklyForecast";

type View =
  | "overview"
  | "planning"
  | "evaluation"
  | "assumptions"
  | "laboratory"
  | "weekly";
type ErrorCode = keyof typeof messages.es;
const views: View[] = [
  "overview",
  "planning",
  "evaluation",
  "assumptions",
  "laboratory",
  "weekly",
];
const initialLanguage = (): Language =>
  resolveLanguage(
    import.meta.env.VITE_DEFAULT_LANGUAGE,
    sessionStorage.getItem("clinicops-language"),
  );
const formatNumber = (
  value: number | null | undefined,
  lang: Language,
  percent = false,
) => {
  if (value == null || !Number.isFinite(value))
    return messages[lang].unavailable;
  return percent
    ? new Intl.NumberFormat(lang === "es" ? "es-AR" : "en-US", {
        style: "percent",
        minimumFractionDigits: 1,
        maximumFractionDigits: 1,
      }).format(value)
    : new Intl.NumberFormat(lang === "es" ? "es-AR" : "en-US", {
        maximumFractionDigits: 2,
      }).format(value);
};
const summaryColumns = [
  "specialty",
  "booked",
  "attended",
  "no_show",
  "canceled",
  "rescheduled",
  "unresolved",
  "capacity_minutes",
  "booked_minutes",
  "attended_rate",
  "no_show_rate",
  "canceled_rate",
  "rescheduled_rate",
  "utilization",
];
const evalColumns = [
  "specialty",
  "specialty_days",
  "bookings",
  "baseline_mae",
  "alternative_mae",
  "signed_error",
  "interval_days",
  "coverage",
  "interval_width",
  "canceled",
  "rescheduled",
];
const forecastColumns = ["specialty", "booked", "prediction", "lower", "upper"];
const isPercent = (field: string) =>
  field.endsWith("_rate") || field === "utilization" || field === "coverage";

function DataTable({
  rows,
  columns,
  lang,
}: {
  rows: object[];
  columns: string[];
  lang: Language;
}) {
  const t = messages[lang];
  return (
    <div
      className="table-scroll"
      tabIndex={0}
      role="region"
      aria-label={t.tableRegion}
    >
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th scope="col" key={column}>
                {t.fields[column] || column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((record, i) => {
            const row = record as Record<string, unknown>;
            return (
              <tr key={String(row.specialty ?? i)}>
                {columns.map((column) => {
                  const value = row[column];
                  const display =
                    column === "specialty" && typeof value === "string"
                      ? t.specialtiesMap[value] || value
                      : typeof value === "number" || value == null
                        ? formatNumber(
                            value as number | null,
                            lang,
                            isPercent(column),
                          )
                        : String(value);
                  return <td key={column}>{display}</td>;
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function Settings({
  lang,
  onChange,
}: {
  lang: Language;
  onChange: (lang: Language) => void;
}) {
  const [open, setOpen] = useState(false);
  const wrapper = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const t = messages[lang];
  useEffect(() => {
    const outside = (event: MouseEvent) => {
      if (wrapper.current && !wrapper.current.contains(event.target as Node))
        setOpen(false);
    };
    const keyboard = (event: KeyboardEvent) => {
      if (event.key === "Escape" && open) {
        setOpen(false);
        button.current?.focus();
      }
    };
    document.addEventListener("mousedown", outside);
    document.addEventListener("keydown", keyboard);
    return () => {
      document.removeEventListener("mousedown", outside);
      document.removeEventListener("keydown", keyboard);
    };
  }, [open]);
  return (
    <div className="settings" ref={wrapper}>
      <button
        ref={button}
        className="icon-button"
        aria-label={t.settings}
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen(!open)}
      >
        <MoreHorizontal size={21} />
      </button>
      {open && (
        <div className="settings-menu" role="menu" aria-label={t.settings}>
          <div className="menu-label">{t.language}</div>
          {(["es", "en"] as Language[]).map((value) => (
            <button
              role="menuitemradio"
              aria-checked={lang === value}
              key={value}
              onClick={() => {
                onChange(value);
                setOpen(false);
                button.current?.focus();
              }}
            >
              <span>{value === "es" ? t.spanish : t.english}</span>
              {lang === value && <Check size={16} />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Panel({
  kicker,
  title,
  subtitle,
  children,
  aside,
}: {
  kicker: string;
  title: string;
  subtitle?: string;
  children: ReactNode;
  aside?: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panel-head">
        <div>
          <div className="eyebrow">{kicker}</div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {aside}
      </div>
      {children}
    </section>
  );
}

export function App() {
  const [lang, setLang] = useState<Language>(initialLanguage);
  const t = messages[lang];
  const [view, setView] = useState<View>("overview");
  const [labSection, setLabSection] = useState<"collection" | "turnaround">(
    "collection",
  );
  const [seed, setSeed] = useState(42);
  const [seedDraft, setSeedDraft] = useState("42");
  const [seedError, setSeedError] = useState(false);
  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [allMetrics, setAllMetrics] = useState<Metrics | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [target, setTarget] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [metricsLoading, setMetricsLoading] = useState(false);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [revision, setRevision] = useState(0);
  const didInitialize = useRef(false);

  useEffect(() => {
    document.documentElement.lang = lang;
    sessionStorage.setItem("clinicops-language", lang);
  }, [lang]);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    setDataset(null);
    setAllMetrics(null);
    setEvaluation(null);
    setMetrics(null);
    setForecast(null);
    const load = async () => {
      try {
        const d = await api.dataset(seed, controller.signal);
        const m = await api.metrics(d.dataset.dataset_id, controller.signal);
        if (controller.signal.aborted) return;
        setDataset(d);
        setAllMetrics(m);
        const wasInitialized = didInitialize.current;
        setSelected((previous) =>
          wasInitialized
            ? previous.filter((item) => d.specialties.includes(item))
            : d.specialties,
        );
        setStart((old) =>
          old && old >= d.start_date && old <= d.end_date ? old : d.start_date,
        );
        setEnd((old) =>
          old && old >= d.start_date && old <= d.end_date ? old : d.end_date,
        );
        didInitialize.current = true;
      } catch (e) {
        if (!controller.signal.aborted)
          setError(e instanceof ApiError ? e.code : "api_unavailable");
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };
    void load();
    return () => controller.abort();
  }, [seed, revision]);

  useEffect(() => {
    if (
      !dataset ||
      evaluation ||
      (view !== "planning" && view !== "evaluation")
    )
      return;
    const controller = new AbortController();
    api
      .evaluation(dataset.dataset.dataset_id, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setEvaluation(data);
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted)
          setError(e instanceof ApiError ? e.code : "api_unavailable");
      });
    return () => controller.abort();
  }, [dataset, evaluation, view]);

  const validDates = Boolean(
    dataset &&
    start &&
    end &&
    start >= dataset.start_date &&
    end <= dataset.end_date &&
    start <= end,
  );
  const selectedKey = selected.join("\u001f");
  useEffect(() => {
    if (!dataset || !validDates || !selected.length) {
      setMetrics(null);
      setMetricsLoading(false);
      return;
    }
    if (
      allMetrics?.dataset.dataset_id === dataset.dataset.dataset_id &&
      start === dataset.start_date &&
      end === dataset.end_date &&
      selected.length === dataset.specialties.length &&
      dataset.specialties.every((item) => selected.includes(item))
    ) {
      setMetrics(allMetrics);
      setMetricsLoading(false);
      setError("");
      return;
    }
    const controller = new AbortController();
    setMetrics(null);
    setMetricsLoading(true);
    setError("");
    const params = new URLSearchParams({ start_date: start, end_date: end });
    selected.forEach((item) => params.append("specialty", item));
    api
      .metrics(dataset.dataset.dataset_id, controller.signal, params)
      .then((data) => {
        if (!controller.signal.aborted) setMetrics(data);
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted)
          setError(e instanceof ApiError ? e.code : "api_unavailable");
      })
      .finally(() => {
        if (!controller.signal.aborted) setMetricsLoading(false);
      });
    return () => controller.abort();
    // selectedKey represents the API identifiers; labels do not influence requests.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataset, allMetrics, start, end, selectedKey, validDates]);

  const forecastDates = useMemo(() => {
    if (!allMetrics || !evaluation) return [];
    return [
      ...new Set(
        allMetrics.rows
          .filter(
            (row) =>
              selected.includes(row.specialty) &&
              row.booked > 0 &&
              row.date >= evaluation.calibration_end_exclusive,
          )
          .map((row) => row.date),
      ),
    ].sort();
  }, [allMetrics, evaluation, selectedKey]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!forecastDates.includes(target)) setTarget(forecastDates[0] || "");
  }, [forecastDates, target]);
  useEffect(() => {
    if (view !== "planning" || !dataset || !target || !selected.length) {
      setForecast(null);
      setForecastLoading(false);
      return;
    }
    const controller = new AbortController();
    setForecast(null);
    setForecastLoading(true);
    setError("");
    api
      .forecast(dataset.dataset.dataset_id, target, selected, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setForecast(data);
      })
      .catch((e: unknown) => {
        if (!controller.signal.aborted)
          setError(e instanceof ApiError ? e.code : "api_unavailable");
      })
      .finally(() => {
        if (!controller.signal.aborted) setForecastLoading(false);
      });
    return () => controller.abort();
  }, [dataset, target, selectedKey, view]); // eslint-disable-line react-hooks/exhaustive-deps

  const errorValue = t[error as ErrorCode];
  const errorText = error
    ? typeof errorValue === "string"
      ? errorValue
      : t.api_unavailable
    : "";
  const applySeed = (event: FormEvent) => {
    event.preventDefault();
    const value = Number(seedDraft);
    if (
      !/^\d+$/.test(seedDraft) ||
      !Number.isSafeInteger(value) ||
      value > 2147483647
    ) {
      setSeedError(true);
      return;
    }
    setSeedError(false);
    setDataset(null);
    setMetrics(null);
    setForecast(null);
    if (seed === value) setRevision((n) => n + 1);
    else setSeed(value);
  };
  const navLabels = [
    t.overviewNav,
    t.planningNav,
    t.evaluationNav,
    t.assumptionsNav,
    lang === "es" ? "Laboratorio" : "Laboratory",
    lang === "es" ? "Turnos semanales" : "Weekly bookings",
  ];
  const pageTitle =
    view === "overview"
      ? t.title
      : view === "planning"
        ? t.planningTitle
        : view === "evaluation"
          ? t.evalTitle
          : view === "assumptions"
            ? t.assumptionsTitle
            : view === "weekly"
              ? lang === "es"
                ? "Pronóstico semanal"
                : "Weekly forecast"
              : labSection === "turnaround"
                ? lang === "es"
                  ? "Procesamiento de laboratorio"
                  : "Laboratory processing"
                : lang === "es"
                  ? "Espera en laboratorio"
                  : "Laboratory waiting";
  const pageSubtitle =
    view === "overview"
      ? t.subtitle
      : view === "planning"
        ? t.planningSub
        : view === "evaluation"
          ? t.evalSub
          : view === "assumptions"
            ? t.assumptionsSub
            : view === "weekly"
              ? lang === "es"
                ? "Estimaciones retrospectivas por especialidad."
                : "Retrospective estimates by specialty."
              : lang === "es"
                ? "Comparación de escenarios sintéticos."
                : "Synthetic scenario comparison.";

  return (
    <div className="app-shell">
      <header className="topbar">
        <a href="/" className="brand">
          <span className="brand-icon">
            <Activity size={19} strokeWidth={2.5} />
          </span>
          <span className="brand-text">
            <strong>
              ClinicOps <span>AI</span>
            </strong>
            <small>{t.brandTag}</small>
          </span>
        </a>
        <div className="top-actions">
          <span className="environment">
            <span className="status-dot" />
            {t.synthetic}
          </span>
          <Settings lang={lang} onChange={setLang} />
        </div>
      </header>
      <div className="shell-body">
        <aside className="sidebar">
          <div className="side-label">{t.dashboard}</div>
          <nav aria-label={t.dashboard} className="navigation">
            {views.map((item, i) => {
              const Icon = [
                LayoutDashboard,
                CalendarDays,
                Activity,
                CircleHelp,
                FlaskConical,
                CalendarRange,
              ][i];
              return (
                <button
                  key={item}
                  aria-label={navLabels[i]}
                  onClick={() => setView(item)}
                  aria-current={view === item ? "page" : undefined}
                  className={view === item ? "active" : ""}
                >
                  <Icon size={17} />
                  <span>{navLabels[i]}</span>
                  {view === item && <span className="nav-indicator" />}
                </button>
              );
            })}
          </nav>
          <div className="sidebar-bottom">
            <div className="side-emblem">
              <Sparkles size={16} />
            </div>
            <div>
              <strong>ClinicOps AI</strong>
              <small>{t.independent}</small>
            </div>
          </div>
        </aside>
        <main className="main-content">
          <div className="main-inner">
            <div className="breadcrumb">
              {t.dashboard}
              <span>/</span>
              <strong>{navLabels[views.indexOf(view)]}</strong>
            </div>
            <div className="page-heading">
              <div>
                <div className="eyebrow">{t.kicker}</div>
                <h1>{pageTitle}</h1>
                <p>{pageSubtitle}</p>
              </div>
              <span className="period-chip">
                <span className="status-dot" />
                {t.local}
              </span>
            </div>
            <div className="notice">
              <div className="notice-icon">
                <FlaskConical size={18} />
              </div>
              <div>
                <strong>{t.noticeTitle}</strong>
                <p>{t.notice}</p>
              </div>
            </div>
            <div
              className={
                view === "laboratory" || view === "weekly"
                  ? "workspace lab-workspace"
                  : "workspace"
              }
            >
              <div className="workspace-content">
                {view === "laboratory" && (
                  <>
                    <nav
                      className="lab-sections"
                      aria-label={
                        lang === "es"
                          ? "Áreas de laboratorio"
                          : "Laboratory areas"
                      }
                    >
                      <button
                        type="button"
                        aria-pressed={labSection === "collection"}
                        onClick={() => setLabSection("collection")}
                      >
                        {lang === "es"
                          ? "Toma de muestras"
                          : "Sample collection"}
                      </button>
                      <button
                        type="button"
                        aria-pressed={labSection === "turnaround"}
                        onClick={() => setLabSection("turnaround")}
                      >
                        {lang === "es"
                          ? "Procesamiento y resultados"
                          : "Processing and results"}
                      </button>
                    </nav>
                    {labSection === "collection" ? (
                      <Laboratory lang={lang} />
                    ) : (
                      <Turnaround lang={lang} />
                    )}
                  </>
                )}
                {view !== "laboratory" && errorText && (
                  <div className="alert" role="alert">
                    <span>{errorText}</span>
                    <button onClick={() => setRevision((n) => n + 1)}>
                      {t.retry}
                    </button>
                  </div>
                )}
                {view !== "laboratory" && loading && !errorText && (
                  <div className="loading" role="status">
                    {t.loading}
                  </div>
                )}
                {view !== "laboratory" && !loading && dataset && (
                  <>
                    {view === "overview" && (
                      <>
                        {!selected.length ? (
                          <div className="empty-state">{t.empty}</div>
                        ) : !validDates ? (
                          <div className="empty-state">{t.invalidDates}</div>
                        ) : metricsLoading ? (
                          <div className="loading" role="status">
                            {t.loading}
                          </div>
                        ) : metrics && metrics.rows.length === 0 ? (
                          <div className="empty-state">{t.noData}</div>
                        ) : (
                          metrics && (
                            <>
                              <div className="section-line">
                                <div className="eyebrow">{t.snapshot}</div>
                                <span>{t.dataThrough}</span>
                              </div>
                              <div className="kpi-grid">
                                <Kpi
                                  icon={<CalendarDays size={19} />}
                                  label={t.bookings}
                                  value={formatNumber(
                                    metrics.totals.booked,
                                    lang,
                                  )}
                                  hint={t.bookingsHint}
                                  tone="mint"
                                />
                                <Kpi
                                  icon={<UsersRound size={19} />}
                                  label={t.noShowRate}
                                  value={formatNumber(
                                    metrics.totals.no_show_rate,
                                    lang,
                                    true,
                                  )}
                                  hint={t.noShowHint}
                                  tone="peach"
                                />
                                <Kpi
                                  icon={<Activity size={19} />}
                                  label={t.utilization}
                                  value={formatNumber(
                                    metrics.totals.utilization,
                                    lang,
                                    true,
                                  )}
                                  hint={t.utilizationHint}
                                  tone="blue"
                                />
                              </div>
                              <Panel
                                kicker={t.trendKicker}
                                title={t.trend}
                                subtitle={t.trendSub}
                              >
                                <Suspense
                                  fallback={
                                    <div className="loading" role="status">
                                      {t.loading}
                                    </div>
                                  }
                                >
                                  <Chart rows={metrics.timeline} lang={lang} />
                                </Suspense>
                              </Panel>
                              <Panel
                                kicker={t.specialtiesKicker}
                                title={t.specialtiesTitle}
                                subtitle={t.specialtiesSub}
                              >
                                <DataTable
                                  rows={metrics.summary}
                                  columns={summaryColumns}
                                  lang={lang}
                                />
                              </Panel>
                            </>
                          )
                        )}
                      </>
                    )}
                    {view === "weekly" && (
                      <WeeklyForecast
                        datasetId={dataset.dataset.dataset_id}
                        lang={lang}
                      />
                    )}
                    {view === "planning" && (
                      <Panel
                        kicker={t.planningKicker}
                        title={t.planningTitle}
                        subtitle={t.planningSub}
                      >
                        {!selected.length ? (
                          <div className="empty-state">{t.empty}</div>
                        ) : !evaluation ? (
                          !errorText && (
                            <div className="loading" role="status">
                              {t.loading}
                            </div>
                          )
                        ) : !forecastDates.length ? (
                          <div className="empty-state">{t.noForecasts}</div>
                        ) : (
                          <>
                            <div className="forecast-controls">
                              <label>
                                {t.forecastDate}
                                <span className="select-wrap">
                                  <select
                                    value={target}
                                    onChange={(e) => {
                                      setForecast(null);
                                      setTarget(e.target.value);
                                    }}
                                  >
                                    {forecastDates.map((d) => (
                                      <option key={d} value={d}>
                                        {d}
                                      </option>
                                    ))}
                                  </select>
                                  <ChevronDown size={15} />
                                </span>
                              </label>
                              {forecast && (
                                <span className="cutoff">
                                  <Clock3 size={15} />
                                  {t.cutoff}:{" "}
                                  {forecast.cutoff
                                    .replace("T", " ")
                                    .replace(
                                      "-03:00",
                                      " (America/Argentina/Buenos_Aires)",
                                    )}
                                </span>
                              )}
                            </div>
                            {forecastLoading ? (
                              <div className="loading" role="status">
                                {t.loading}
                              </div>
                            ) : (
                              forecast && (
                                <DataTable
                                  rows={forecast.rows}
                                  columns={forecastColumns}
                                  lang={lang}
                                />
                              )
                            )}
                            <p className="footnote">{t.forecastNote}</p>
                          </>
                        )}
                      </Panel>
                    )}
                    {view === "evaluation" && !evaluation && !errorText && (
                      <div className="loading" role="status">
                        {t.loading}
                      </div>
                    )}
                    {view === "evaluation" && evaluation && (
                      <Panel
                        kicker={t.evalKicker}
                        title={t.evalTitle}
                        subtitle={t.evalSub}
                      >
                        <div className="evaluation-meta">
                          <div>
                            <span>{t.selectedModel}</span>
                            <strong>{t[evaluation.selected_model]}</strong>
                          </div>
                          <div>
                            <span>{t.trainingEnd}</span>
                            <strong>{evaluation.training_end_exclusive}</strong>
                          </div>
                          <div>
                            <span>{t.calibrationEnd}</span>
                            <strong>
                              {evaluation.calibration_end_exclusive}
                            </strong>
                          </div>
                        </div>
                        {selected.length ? (
                          <DataTable
                            rows={evaluation.rows.filter((r) =>
                              selected.includes(r.specialty),
                            )}
                            columns={evalColumns}
                            lang={lang}
                          />
                        ) : (
                          <div className="empty-state">{t.empty}</div>
                        )}
                        <p className="footnote">
                          {t.evaluationNote} · {t.exclusive}
                        </p>
                      </Panel>
                    )}
                    {view === "assumptions" && (
                      <Panel
                        kicker={t.assumptionsKicker}
                        title={t.assumptionsTitle}
                        subtitle={t.assumptionsSub}
                      >
                        <div className="assumption-copy">
                          <p>{t.assumptionsText}</p>
                          <p>{t.localText}</p>
                        </div>
                        <h3 className="subheading">{t.config}</h3>
                        <dl className="config-grid">
                          <div>
                            <dt>{t.datasetId}</dt>
                            <dd>{dataset.dataset.dataset_id}</dd>
                          </div>
                          <div>
                            <dt>{t.origin}</dt>
                            <dd>{t.synthetic}</dd>
                          </div>
                          <div>
                            <dt>{t.generator}</dt>
                            <dd>{dataset.dataset.generator_version}</dd>
                          </div>
                          {Object.entries(dataset.dataset.config).map(
                            ([key, value]) => (
                              <div key={key}>
                                <dt>{t.fields[key] || key}</dt>
                                <dd>{String(value)}</dd>
                              </div>
                            ),
                          )}
                        </dl>
                      </Panel>
                    )}
                  </>
                )}
              </div>
              {view !== "laboratory" && view !== "weekly" && (
                <aside className="filters" aria-label={t.filters}>
                  <div className="filters-head">
                    <div>
                      <div className="eyebrow">{t.filters}</div>
                      <h2>{t.filterCaption}</h2>
                    </div>
                    <SlidersHorizontal size={17} />
                  </div>
                  <form className="filter-group" onSubmit={applySeed}>
                    <label htmlFor="seed">{t.seed}</label>
                    <div className="seed-control">
                      <input
                        id="seed"
                        type="number"
                        min="0"
                        max="2147483647"
                        step="1"
                        value={seedDraft}
                        onChange={(e) => setSeedDraft(e.target.value)}
                      />
                      <button type="submit">{t.apply}</button>
                    </div>
                    {seedError && (
                      <span className="field-error" role="alert">
                        {t.invalidSeed}
                      </span>
                    )}
                  </form>
                  <fieldset className="filter-group specialties">
                    <legend>{t.specialties}</legend>
                    <p className="specialty-help">{t.specialtyHelp}</p>
                    <button
                      type="button"
                      className="specialty-all"
                      disabled={
                        !dataset ||
                        selected.length === dataset.specialties.length
                      }
                      onClick={() => {
                        if (!dataset) return;
                        setMetrics(null);
                        setForecast(null);
                        setSelected(dataset.specialties);
                      }}
                    >
                      {t.allSpecialties}
                    </button>
                    {dataset?.specialties.map((item) => (
                      <div className="specialty-row" key={item}>
                        <label className="check-row">
                          <input
                            type="checkbox"
                            checked={selected.includes(item)}
                            onChange={(e) => {
                              setMetrics(null);
                              setForecast(null);
                              setSelected((old) =>
                                e.target.checked
                                  ? [...old, item]
                                  : old.filter((value) => value !== item),
                              );
                            }}
                          />
                          <span>{t.specialtiesMap[item] || item}</span>
                        </label>
                        <button
                          type="button"
                          className="specialty-only"
                          aria-label={`${t.onlySpecialty} ${t.specialtiesMap[item] || item}`}
                          disabled={
                            selected.length === 1 && selected[0] === item
                          }
                          onClick={() => {
                            setMetrics(null);
                            setForecast(null);
                            setSelected([item]);
                          }}
                        >
                          {t.only}
                        </button>
                      </div>
                    ))}
                  </fieldset>
                  <div className="filter-group dates">
                    <div className="filter-title">{t.period}</div>
                    <label htmlFor="start-date">{t.from}</label>
                    <input
                      id="start-date"
                      type="date"
                      value={start}
                      min={dataset?.start_date}
                      max={dataset?.end_date}
                      onChange={(e) => {
                        setMetrics(null);
                        setStart(e.target.value);
                      }}
                    />
                    <label htmlFor="end-date">{t.to}</label>
                    <input
                      id="end-date"
                      type="date"
                      value={end}
                      min={dataset?.start_date}
                      max={dataset?.end_date}
                      onChange={(e) => {
                        setMetrics(null);
                        setEnd(e.target.value);
                      }}
                    />
                    {dataset && !validDates && (
                      <span className="field-error" role="alert">
                        {t.invalidDates}
                      </span>
                    )}
                  </div>
                  <div className="filter-source">
                    <Database size={15} />
                    <div>
                      <span>{t.source}</span>
                      <strong>{t.sourceText}</strong>
                      {dataset && (
                        <small>
                          {t.generator} {dataset.dataset.generator_version}
                        </small>
                      )}
                    </div>
                  </div>
                </aside>
              )}
            </div>
            <footer className="footer">
              <span>
                ClinicOps AI <span>·</span> {t.independent}
              </span>
              <span>
                {t.synthetic} <span>·</span> {t.local}
              </span>
            </footer>
          </div>
        </main>
      </div>
    </div>
  );
}

function Kpi({
  icon,
  label,
  value,
  hint,
  tone,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  hint: string;
  tone: string;
}) {
  return (
    <article className="kpi-card">
      <div className="kpi-top">
        <span className={`kpi-icon ${tone}`}>{icon}</span>
      </div>
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      <div className="kpi-hint">{hint}</div>
    </article>
  );
}
