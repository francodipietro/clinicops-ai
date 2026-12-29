import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { execFileSync } from "node:child_process";

const count = (value: number) =>
  new Intl.NumberFormat("es-AR", { maximumFractionDigits: 2 }).format(value);
const percent = (value: number) =>
  new Intl.NumberFormat("es-AR", {
    style: "percent",
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  }).format(value);

// spec003:R3,R7,R10 — The initial series visibly animates without a duplicate metrics request.
test("visible_animation_and_specialty_selection", async ({ page }) => {
  const metricRequests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.endsWith("/metrics"))
      metricRequests.push(request.url());
  });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  await page.locator(".chart canvas").first().waitFor({ state: "attached" });
  const distinctFrames = await page
    .locator(".chart canvas")
    .first()
    .evaluate(async (node) => {
      const canvas = node as HTMLCanvasElement;
      const frames = new Set<string>();
      for (let i = 0; i < 15; i++) {
        frames.add(canvas.toDataURL());
        await new Promise((resolve) => setTimeout(resolve, 60));
      }
      return frames.size;
    });
  expect(distinctFrames).toBeGreaterThan(1);
  expect(metricRequests).toHaveLength(1);
  await expect(
    page.getByText("Elegí una o varias.", { exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Ver solo Cardiología" }).click();
  await expect(page.getByLabel("Cardiología", { exact: true })).toBeChecked();
  await expect(page.getByLabel("Pediatría", { exact: true })).not.toBeChecked();
  await expect(
    page.locator("main .panel").last().locator("tbody tr"),
  ).toHaveCount(1);
  await page.getByRole("button", { name: "Seleccionar todas" }).click();
  await expect(page.getByLabel("Pediatría", { exact: true })).toBeChecked();
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  expect(metricRequests).toHaveLength(2);
});

// spec003:R1,R2,R3,R7,R10 — Exercise the real API and an isolated PostgreSQL instance.
test("frontend_api_boundary and seed42_filtered_parity", async ({
  page,
  request,
}) => {
  const requests: { url: string; method: string }[] = [];
  page.on("request", (req) =>
    requests.push({ url: req.url(), method: req.method() }),
  );
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  await expect(page.locator(".kpi-value").nth(1)).toHaveText("12,8%");
  await expect(page.locator(".kpi-value").nth(2)).toHaveText("69,9%");
  await expect(
    page.getByText("Los datos son sintéticos", { exact: false }),
  ).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Serie histórica diaria/ }),
  ).toBeVisible();
  expect(await page.locator("canvas").count()).toBeGreaterThan(0);
  const dataset = await (
    await request.post("/api/v1/datasets", { data: { seed: 42 } })
  ).json();
  const id = dataset.dataset.dataset_id;
  const api = await (
    await request.get(
      `/api/v1/datasets/${id}/metrics?start_date=2025-04-01&end_date=2025-04-01&specialty=Cardiology`,
    )
  ).json();
  for (const label of ["Medicina general", "Dermatología", "Pediatría"])
    await page.getByLabel(label, { exact: true }).uncheck();
  await page.getByLabel("Desde", { exact: true }).fill("2025-04-01");
  await page.getByLabel("Hasta", { exact: true }).fill("2025-04-01");
  await expect(page.locator(".kpi-value").nth(0)).toHaveText(
    count(api.totals.booked),
  );
  await expect(page.locator(".kpi-value").nth(1)).toHaveText(
    percent(api.totals.no_show_rate),
  );
  await expect(page.locator(".kpi-value").nth(2)).toHaveText(
    percent(api.totals.utilization),
  );
  await page.getByText("Ver datos del gráfico").click();
  const row = page.locator(".chart-data tbody tr").first();
  await expect(row.locator("td").nth(0)).toHaveText("2025-04-01");
  await expect(row.locator("td").nth(1)).toHaveText(
    String(api.timeline[0].booked),
  );
  await expect(row.locator("td").nth(2)).toHaveText(
    String(api.timeline[0].no_show),
  );
  expect(
    requests.some(
      (entry) =>
        entry.url.endsWith("/api/v1/datasets") && entry.method === "POST",
    ),
  ).toBe(true);
  expect(requests.some((entry) => entry.url.includes("/metrics"))).toBe(true);
  expect(requests.some((entry) => entry.url.includes("/evaluation"))).toBe(
    false,
  );
  await page
    .getByRole("navigation", { name: "Panel de control" })
    .getByRole("button", { name: "Planificación" })
    .click();
  await expect(page.locator("main table tbody tr")).toHaveCount(1);
  expect(requests.some((entry) => entry.url.includes("/evaluation"))).toBe(
    true,
  );
  expect(requests.some((entry) => entry.url.includes("/forecasts"))).toBe(true);
  await page
    .getByRole("navigation", { name: "Panel de control" })
    .getByRole("button", { name: "Resumen" })
    .click();
  expect(
    requests.every((entry) => entry.url.startsWith("http://127.0.0.1:15173/")),
  ).toBe(true);
  await page.getByLabel("Cardiología", { exact: true }).uncheck();
  await expect(
    page.getByText(
      "Seleccioná al menos una especialidad para ver los resultados.",
    ),
  ).toBeVisible();
});

// spec003:R2,R4 — Data and uncertainty come directly from the API.
test("existing_views_and_provenance and forecast_and_evaluation_parity", async ({
  page,
  request,
}) => {
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  const dataset = await (
    await request.post("/api/v1/datasets", { data: { seed: 42 } })
  ).json();
  const id = dataset.dataset.dataset_id;
  const forecast = await (
    await request.get(`/api/v1/datasets/${id}/forecasts?date=2025-04-01`)
  ).json();
  const nav = page.getByRole("navigation", { name: "Panel de control" });
  await nav.getByRole("button", { name: "Planificación" }).click();
  await expect(page.getByLabel("Fecha del turno")).toHaveValue("2025-04-01");
  const table = page.locator("main table").first();
  await expect(table.locator("tbody tr")).toHaveCount(4);
  const cardiology = forecast.rows.find(
    (row: { specialty: string }) => row.specialty === "Cardiology",
  );
  const row = table.locator("tbody tr").filter({ hasText: "Cardiología" });
  await expect(row.locator("td").nth(1)).toHaveText(count(cardiology.booked));
  await expect(row.locator("td").nth(2)).toHaveText(
    count(cardiology.prediction),
  );
  const names: Record<string, string> = {
    "General medicine": "Medicina general",
    Cardiology: "Cardiología",
    Dermatology: "Dermatología",
    Pediatrics: "Pediatría",
  };
  for (const expected of forecast.rows) {
    const current = table
      .locator("tbody tr")
      .filter({ hasText: names[expected.specialty] });
    for (const [index, key] of [
      "booked",
      "prediction",
      "lower",
      "upper",
    ].entries()) {
      await expect(current.locator("td").nth(index + 1)).toHaveText(
        expected[key] == null ? "No disponible" : count(expected[key]),
      );
    }
  }
  await expect(
    page.getByText("Corte simulado", { exact: false }),
  ).toBeVisible();
  await expect(
    page.getByText("no una medida de su efectividad", { exact: false }).first(),
  ).toBeVisible();
  await nav.getByRole("button", { name: "Evaluación" }).click();
  await expect(page.getByText("Línea de base", { exact: true })).toBeVisible();
  await expect(page.getByText("2025-01-01", { exact: true })).toBeVisible();
  const evaluation = await (
    await request.get(`/api/v1/datasets/${id}/evaluation`)
  ).json();
  for (const expected of evaluation.rows) {
    const current = page
      .locator("main table tbody tr")
      .filter({ hasText: names[expected.specialty] });
    await expect(current.locator("td").nth(1)).toHaveText(
      count(expected.specialty_days),
    );
    await expect(current.locator("td").nth(2)).toHaveText(
      count(expected.bookings),
    );
  }
  await nav.getByRole("button", { name: "Supuestos" }).click();
  await expect(page.getByText(id, { exact: true })).toBeVisible();
  await expect(
    page.getByText("sin autenticación", { exact: false }),
  ).toBeVisible();
});

// spec003:R5,R6 — Retain API IDs and filters through language changes and small viewports.
test("language_settings_preserve_filters and light_and_responsive_layout", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  for (const label of ["Medicina general", "Dermatología", "Pediatría"])
    await page.getByLabel(label, { exact: true }).uncheck();
  await page.getByLabel("Desde", { exact: true }).fill("2025-04-01");
  await page.getByLabel("Hasta", { exact: true }).fill("2025-04-01");
  const settings = page.getByRole("button", { name: "Configuración" });
  await settings.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("menu", { name: "Configuración" })).toBeVisible();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(
    page.getByRole("heading", { name: "Operations overview" }),
  ).toBeVisible();
  await expect(page.getByLabel("Cardiology", { exact: true })).toBeChecked();
  await expect(page.getByLabel("From", { exact: true })).toHaveValue(
    "2025-04-01",
  );
  await expect(page.getByLabel("To", { exact: true })).toHaveValue(
    "2025-04-01",
  );
  await expect(
    page.getByText("Cardiology", { exact: true }).first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByRole("menuitemradio", { name: "Español" }).click();
  await expect(
    page.getByRole("heading", { name: "Panorama operativo" }),
  ).toBeVisible();
  await expect(page.getByLabel("Cardiología", { exact: true })).toBeChecked();
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
  expect(
    await page.evaluate(
      () => getComputedStyle(document.documentElement).backgroundColor,
    ),
  ).toBe("rgb(246, 248, 246)");
  await page.setViewportSize({ width: 1280, height: 800 });
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
});

// spec003:R8 — The non-graphical equivalent remains available with reduced motion.
test("chart_reduced_motion_and_table", async ({ page, request }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  const dataset = await (
    await request.post("/api/v1/datasets", { data: { seed: 42 } })
  ).json();
  const metrics = await (
    await request.get(`/api/v1/datasets/${dataset.dataset.dataset_id}/metrics`)
  ).json();
  await expect(
    page.getByRole("img", { name: /Serie histórica diaria/ }),
  ).toHaveAttribute("data-motion", "reduced");
  await page.getByText("Ver datos del gráfico").click();
  await expect(page.locator(".chart-data tbody tr")).toHaveCount(
    metrics.timeline.length,
  );
  const first = page.locator(".chart-data tbody tr").first();
  await expect(first.locator("td").nth(0)).toHaveText(metrics.timeline[0].date);
  await expect(first.locator("td").nth(1)).toHaveText(
    String(metrics.timeline[0].booked),
  );
  await expect(first.locator("td").nth(2)).toHaveText(
    String(metrics.timeline[0].no_show),
  );
  const visibleRows = await page
    .locator(".chart-data tbody tr")
    .evaluateAll((rows) =>
      rows.map((row) =>
        Array.from(row.querySelectorAll("td"), (cell) => cell.textContent),
      ),
    );
  expect(visibleRows).toEqual(
    metrics.timeline.map(
      (row: { date: string; booked: number; no_show: number }) => [
        row.date,
        String(row.booked),
        String(row.no_show),
      ],
    ),
  );
  await page.getByRole("button", { name: "Configuración" }).focus();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Escape");
  await expect(
    page.getByRole("button", { name: "Configuración" }),
  ).toBeFocused();
});

// spec003:R9 — Show distinct localized errors, loading and recovery; never show stale results.
test("api_loading_and_errors", async ({ page }) => {
  let fail = true;
  await page.route("**/api/v1/datasets", async (route) => {
    if (!fail) return route.continue();
    await new Promise((resolve) => setTimeout(resolve, 900));
    return route.fulfill({
      status: 409,
      contentType: "application/json",
      body: JSON.stringify({
        error: { code: "dataset_limit_reached", message: "limit" },
      }),
    });
  });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("status")).toContainText("Cargando");
  await expect(page.getByRole("alert")).toContainText(
    "límite de conjuntos sintéticos",
  );
  await expect(page.getByText("21.207", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(page.getByRole("alert")).toContainText("dataset limit");
  fail = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("21,207", { exact: true })).toBeVisible();
});

// spec003:R8 — Automated accessibility checks complement keyboard and data-table tests.
test("accessible_dashboard_views", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  for (const name of ["Resumen", "Planificación", "Evaluación", "Supuestos"]) {
    await page.getByRole("button", { name, exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  }
  await page.getByRole("button", { name: "Configuración" }).click();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
});

// spec003:R9 — A rejected filter and a disconnected API must never display stale results.
test("validation_and_connection_errors_are_localized", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  await page.route("**/api/v1/datasets/*/metrics?*", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 900));
    return route.fulfill({
      status: 422,
      contentType: "application/json",
      body: JSON.stringify({
        error: { code: "invalid_date_range", message: "invalid" },
      }),
    });
  });
  await page.getByLabel("Pediatría", { exact: true }).uncheck();
  await expect(page.getByRole("status")).toContainText("Cargando");
  await expect(page.locator(".kpi-value")).toHaveCount(0);
  await expect(page.getByRole("alert")).toContainText("rango de fechas");
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(page.getByRole("alert")).toContainText("date range");
  await expect(page.locator(".kpi-value")).toHaveCount(0);
  await page.unroute("**/api/v1/datasets/*/metrics?*");
  await page.route("**/api/v1/datasets", (route) =>
    route.abort("connectionfailed"),
  );
  await page.reload();
  await expect(page.getByRole("alert")).toContainText(
    "API or database is unavailable",
  );
  await expect(page.locator(".kpi-value")).toHaveCount(0);
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByRole("menuitemradio", { name: "Español" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "No se pudo conectar con la API",
  );
});

// spec003:R10 — Build and serve a complete local flow using the isolated API and database.
test("frontend_local_end_to_end", async ({ page }) => {
  execFileSync("npm", ["run", "build"], { stdio: "pipe" });
  await page.goto("/");
  await expect(page.getByText("21.207", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "Planificación", exact: true })
    .click();
  await expect(page.locator("main table tbody tr")).toHaveCount(4);
});

// spec003:R1,R3 — Changing the seed uses API-created datasets and restores prior results.
test("dataset_seed_change_and_reuse", async ({ page, request }) => {
  await page.goto("/");
  await expect(page.locator(".kpi-value").nth(0)).toHaveText("21.207");
  await page.getByLabel("Semilla sintética").fill("43");
  await page.getByRole("button", { name: "Aplicar" }).click();
  await expect
    .poll(
      async () => {
        const response = await request.post("/api/v1/datasets", {
          data: { seed: 43 },
        });
        return response.status();
      },
      { timeout: 60000 },
    )
    .toBe(200);
  const dataset = await (
    await request.post("/api/v1/datasets", { data: { seed: 43 } })
  ).json();
  const metrics = await (
    await request.get(`/api/v1/datasets/${dataset.dataset.dataset_id}/metrics`)
  ).json();
  await expect(page.locator(".kpi-value").nth(0)).toHaveText(
    count(metrics.totals.booked),
  );
  await page.getByLabel("Semilla sintética").fill("42");
  await page.getByRole("button", { name: "Aplicar" }).click();
  await expect(page.locator(".kpi-value").nth(0)).toHaveText("21.207");
});

// spec003:R5 — Verify the actual built artifact honors the configured English default.
test("configured_english_build_default", async ({ page, browser }) => {
  const { mkdtempSync, readFileSync, rmSync } = await import("node:fs");
  const { tmpdir } = await import("node:os");
  const path = await import("node:path");
  const http = await import("node:http");
  const output = mkdtempSync(path.join(tmpdir(), "clinicops-english-build-"));
  let server: import("node:http").Server | undefined;
  try {
    execFileSync("npm", ["run", "build", "--", "--outDir", output], {
      stdio: "pipe",
      env: { ...process.env, VITE_DEFAULT_LANGUAGE: "en" },
    });
    server = http.createServer((req, res) => {
      const pathname = new URL(req.url || "/", "http://localhost").pathname;
      const relative =
        pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
      const file = path.resolve(output, relative);
      if (!file.startsWith(output + path.sep)) {
        res.writeHead(404).end();
        return;
      }
      try {
        const type = file.endsWith(".html")
          ? "text/html"
          : file.endsWith(".css")
            ? "text/css"
            : "text/javascript";
        res.writeHead(200, { "content-type": type }).end(readFileSync(file));
      } catch {
        res.writeHead(404).end();
      }
    });
    await new Promise<void>((resolve) =>
      server!.listen(0, "127.0.0.1", resolve),
    );
    const port = (server.address() as import("node:net").AddressInfo).port;
    const mockApi = async (contextPage: typeof page) => {
      await contextPage.route("**/api/v1/**", async (route) => {
        const url = new URL(route.request().url());
        const name = url.pathname.endsWith("/datasets")
          ? "dataset"
          : url.pathname.endsWith("/metrics")
            ? "metrics"
            : url.pathname.endsWith("/evaluation")
              ? "evaluation"
              : "forecast";
        await route.fulfill({
          contentType: "application/json",
          body: readFileSync(
            path.join("tests", "fixtures", `${name}.json`),
            "utf8",
          ),
        });
      });
    };
    await mockApi(page);
    await page.goto(`http://127.0.0.1:${port}/`);
    await expect(
      page.getByRole("heading", { name: "Operations overview" }),
    ).toBeVisible();
    await expect(page.getByText("21,207", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Settings" }).click();
    await page.getByRole("menuitemradio", { name: "Español" }).click();
    await page.reload();
    await expect(
      page.getByRole("heading", { name: "Panorama operativo" }),
    ).toBeVisible();
    const fresh = await browser.newContext();
    try {
      const second = await fresh.newPage();
      await mockApi(second);
      await second.goto(`http://127.0.0.1:${port}/`);
      await expect(
        second.getByRole("heading", { name: "Operations overview" }),
      ).toBeVisible();
    } finally {
      await fresh.close();
    }
  } finally {
    if (server)
      await new Promise<void>((resolve, reject) =>
        server!.close((error) => (error ? reject(error) : resolve())),
      );
    rmSync(output, { recursive: true, force: true });
  }
});

// spec003:R3,R4 — Missing denominators and forecast intervals remain unavailable, not zero.
test("unavailable_metrics_and_forecasts", async ({ page }) => {
  await page.route("**/api/v1/datasets/*/metrics**", async (route) => {
    const original = await route.fetch();
    const body = await original.json();
    body.totals.no_show_rate = null;
    body.totals.utilization = null;
    await route.fulfill({ response: original, json: body });
  });
  await page.route("**/api/v1/datasets/*/forecasts**", async (route) => {
    const original = await route.fetch();
    const body = await original.json();
    body.rows[0] = {
      ...body.rows[0],
      prediction: null,
      lower: null,
      upper: null,
      reason: "insufficient_history",
    };
    await route.fulfill({ response: original, json: body });
  });
  await page.goto("/");
  await expect(page.locator(".kpi-value").nth(0)).toHaveText("21.207");
  await expect(page.locator(".kpi-value").nth(1)).toHaveText("No disponible");
  await expect(page.locator(".kpi-value").nth(2)).toHaveText("No disponible");
  await page
    .getByRole("button", { name: "Planificación", exact: true })
    .click();
  const first = page.locator("main table tbody tr").first();
  await expect(first.locator("td").nth(2)).toHaveText("No disponible");
  await expect(first.locator("td").nth(3)).toHaveText("No disponible");
  await expect(first.locator("td").nth(4)).toHaveText("No disponible");
});

// spec004:R6 — API parity, language and infeasible scenarios in the laboratory view.
test("lab_dashboard_parity", async ({ page, request }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Laboratorio", exact: true }).click();
  await page.getByLabel("Simulaciones", { exact: true }).fill("2");
  const expected = await (
    await request.post("/api/v1/laboratory/comparisons", {
      data: {
        seed: 42,
        start_date: "2025-04-01",
        days: 30,
        replications: 2,
        qualified: true,
        available: true,
      },
    })
  ).json();
  await page.getByRole("button", { name: "Comparar escenarios" }).click();
  await expect(
    page.getByText("Escenario factible según los supuestos modelados"),
  ).toBeVisible();
  await expect(page.locator("#lab-details + p strong")).toHaveText(
    `${expected.window_start}–${expected.window_end}`,
  );
  const row = page
    .getByRole("row")
    .filter({ hasText: "Espera mediana con turno" });
  await expect(row.locator("td").nth(0)).toContainText(
    count(expected.metrics.appointments_median.baseline.mean),
  );
  await expect(page.locator(".lab-insight-card").nth(1)).toContainText(
    count(Math.abs(expected.metrics.appointments_median.difference.mean)),
  );
  await expect(page.locator(".lab-insight-card").nth(3)).toContainText(
    count(expected.metrics.administrative_hours_lost.alternative.mean),
  );
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.getByLabel("Disponible durante las dos horas").uncheck();
  await expect(
    page.getByRole("heading", { name: "Resultados por período" }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Comparar escenarios" }).click();
  await expect(
    page.getByText("Escenario no factible", { exact: false }),
  ).toBeVisible();
  await expect(page.locator(".lab-insight-card").nth(0)).toContainText(
    "No factible",
  );
  await expect(page.locator(".lab-insight-card").nth(3)).toContainText(
    "No disponible",
  );
  await expect(
    page
      .getByRole("row")
      .filter({ hasText: "Espera mediana con turno" })
      .locator("td")
      .nth(1),
  ).toHaveText("No disponible");
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(
    page.getByText("Scenario infeasible", { exact: false }),
  ).toBeVisible();
});

// spec004:A1–A4 — Concise summary uses API data and clears stale results.
test("lab_decision_summary", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/");
  await page.getByRole("button", { name: "Laboratorio", exact: true }).click();
  await page.getByLabel("Simulaciones", { exact: true }).fill("2");
  let mode: "signed" | "empty" | "error" = "signed";
  await page.route("**/api/v1/laboratory/comparisons", async (route) => {
    if (mode === "error") {
      await new Promise((resolve) => setTimeout(resolve, 400));
      return route.abort();
    }
    const original = await route.fetch();
    const data = await original.json();
    data.metrics.appointments_median.difference.mean =
      mode === "signed" ? -3.5 : 0;
    data.metrics.walkins_median.difference.mean =
      mode === "signed" ? 2.5 : null;
    data.metrics.administrative_hours_lost.alternative.mean =
      mode === "signed" ? 12 : null;
    return route.fulfill({ response: original, json: data });
  });
  await page.getByRole("button", { name: "Comparar escenarios" }).click();
  const cards = page.locator(".lab-insight-card");
  await expect(cards).toHaveCount(4);
  await expect(cards.nth(1)).toContainText("3,5 min");
  await expect(cards.nth(1)).toContainText("Menor espera mediana");
  await expect(cards.nth(2)).toContainText("2,5 min");
  await expect(cards.nth(2)).toContainText("Mayor espera mediana");
  await expect(cards.nth(3)).toContainText("12");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  mode = "empty";
  await page.getByRole("button", { name: "Comparar escenarios" }).click();
  await expect(cards.nth(1)).toContainText("Espera mediana sin cambios");
  await expect(cards.nth(2)).toContainText("No disponible");
  await expect(cards.nth(3)).toContainText("No disponible");
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(cards.nth(1)).toContainText("No change in median wait");
  await expect(cards.nth(2)).toContainText("Unavailable");
  mode = "error";
  await page.getByRole("button", { name: "Compare scenarios" }).click();
  await expect(cards).toHaveCount(0);
  await expect(page.getByRole("status")).toContainText("Simulating");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(cards).toHaveCount(0);
});

// spec005:R7 — real API results, scenario feasibility, responsive accessibility and language.
test("turnaround_dashboard_parity", async ({ page, request }) => {
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/");
  await page.getByRole("button", { name: "Laboratorio", exact: true }).click();
  await page
    .getByRole("button", { name: "Procesamiento y resultados" })
    .focus();
  await page.keyboard.press("Enter");
  await page.getByLabel("Días calendario", { exact: true }).fill("3");
  await page.getByLabel("Simulaciones", { exact: true }).fill("2");
  const payload = {
    seed: 42,
    start_date: "2025-04-01",
    days: 3,
    replications: 2,
    courier_available: true,
  };
  const expected = await (
    await request.post("/api/v1/laboratory/turnaround-comparisons", {
      data: payload,
    })
  ).json();
  await page.getByRole("button", { name: "Comparar retiros" }).click();
  await expect(
    page
      .getByText("Factible bajo los supuestos del modelo", { exact: true })
      .first(),
  ).toBeVisible();
  const referred = page
    .getByRole("row")
    .filter({ hasText: "Derivados · mediana (h)" });
  await expect(referred.locator("td").nth(0)).toContainText(
    count(expected.metrics.referred_median.baseline.mean),
  );
  const pending = page
    .getByRole("row")
    .filter({ hasText: "Derivados · pendientes al corte" });
  await expect(pending.locator("td").nth(0)).toContainText(
    count(expected.metrics.referred_censored.baseline.mean),
  );
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page
    .getByLabel("Mensajero disponible para el retiro adicional")
    .uncheck();
  await expect(
    page.getByRole("heading", { name: "Detalle de la comparación" }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Comparar retiros" }).click();
  await expect(
    page
      .getByText("No factible: falta disponibilidad del mensajero", {
        exact: true,
      })
      .first(),
  ).toBeVisible();
  await expect(referred.locator("td").nth(1)).toHaveText("No disponible");
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(
    page
      .getByText("Infeasible: courier is not available", { exact: true })
      .first(),
  ).toBeVisible();
  await expect(
    page
      .getByRole("row")
      .filter({ hasText: "Referred · median (h)" })
      .locator("td")
      .nth(1),
  ).toHaveText("Unavailable");
});

// spec005:R7 — missing values and pending/error states never present stale results.
test("turnaround_empty_and_errors", async ({ page, request }) => {
  const body = {
    seed: 42,
    start_date: "2025-04-05",
    days: 2,
    replications: 1,
    courier_available: true,
  };
  const empty = await (
    await request.post("/api/v1/laboratory/turnaround-comparisons", {
      data: body,
    })
  ).json();
  await page.goto("/");
  await page.getByRole("button", { name: "Laboratorio", exact: true }).click();
  await page
    .getByRole("button", { name: "Procesamiento y resultados" })
    .click();
  await page.getByLabel("Inicio de la cohorte").fill(body.start_date);
  await page.getByLabel("Días calendario").fill("2");
  await page.getByLabel("Simulaciones", { exact: true }).fill("1");
  let failure = false;
  await page.route(
    "**/api/v1/laboratory/turnaround-comparisons",
    async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 500));
      return failure
        ? route.abort()
        : route.fulfill({ status: 200, json: empty });
    },
  );
  await page.getByRole("button", { name: "Comparar retiros" }).click();
  await expect(page.getByRole("status")).toContainText("Simulando");
  const row = page
    .getByRole("row")
    .filter({ hasText: "Internos · mediana (h)" });
  await expect(row.locator("td").first()).toHaveText("No disponible");
  failure = true;
  await page.getByRole("button", { name: "Comparar retiros" }).click();
  await expect(
    page.getByRole("heading", { name: "Detalle de la comparación" }),
  ).toHaveCount(0);
  await expect(page.getByRole("status")).toContainText("Simulando");
  await expect(page.getByRole("alert")).toContainText("No se pudo calcular");
  await expect(
    page.getByRole("heading", { name: "Detalle de la comparación" }),
  ).toHaveCount(0);
});

// spec006:R6,R7 — weekly dashboard uses the API and preserves filters across languages.
test("weekly_forecast_dashboard", async ({ page, request }) => {
  await page.setViewportSize({ width: 320, height: 850 });
  const requests: string[] = [];
  page.on("request", (r) => requests.push(r.url()));
  await page.goto("/");
  const nav = page.getByRole("button", {
    name: "Turnos semanales",
    exact: true,
  });
  await nav.focus();
  await page.keyboard.press("Enter");
  const d = await (
    await request.post("/api/v1/datasets", { data: { seed: 42 } })
  ).json();
  const result = await (
    await request.get(
      `/api/v1/datasets/${d.dataset.dataset_id}/weekly-booking-forecasts`,
    )
  ).json();
  await expect(
    page.getByText("Datos sintéticos. Se pronostican turnos registrados", {
      exact: false,
    }),
  ).toBeVisible();
  const first = result.rows[0];
  await expect(
    page.locator(".weekly-panel .lab-insight-card").nth(1),
  ).toContainText(count(first.booked_at_issue));
  await expect(
    page.locator(".weekly-panel .lab-insight-card").nth(2),
  ).toContainText(count(first.prediction));
  await expect(
    page.locator(".weekly-panel .lab-insight-card").nth(3),
  ).toContainText(count(first.lower));
  await expect(
    page.getByRole("img", { name: /Serie semanal de turnos observados/ }),
  ).toBeVisible();
  await page.getByText("Ver datos del gráfico").click();
  const chartRow = page.locator(".weekly-panel .chart-data tbody tr").first();
  await expect(chartRow.locator("td").first()).toHaveText(
    count(first.observed),
  );
  await expect(chartRow.locator("td").nth(1)).toHaveText(
    count(first.prediction),
  );
  await page
    .getByRole("combobox", { name: "Especialidad", exact: true })
    .selectOption("Cardiology");
  await page
    .getByRole("combobox", { name: "Semana pronosticada", exact: true })
    .selectOption("2025-04-07");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(
    requests.some((url) => url.includes("/weekly-booking-forecasts")),
  ).toBe(true);
  await page.getByRole("button", { name: "Configuración" }).click();
  await page.getByRole("menuitemradio", { name: "English" }).click();
  await expect(
    page.getByRole("combobox", { name: "Specialty", exact: true }),
  ).toHaveValue("Cardiology");
  await expect(
    page.getByRole("combobox", { name: "Forecast week", exact: true }),
  ).toHaveValue("2025-04-07");
  await expect(
    page.getByText("not total demand", { exact: false }),
  ).toBeVisible();
});

// spec006:R6 — pending, rejected and sparse responses must not display stale estimates.
test("weekly_forecast_loading_and_unavailable", async ({ page, request }) => {
  const d = await (
    await request.post("/api/v1/datasets", { data: { seed: 42 } })
  ).json();
  const data = await (
    await request.get(
      `/api/v1/datasets/${d.dataset.dataset_id}/weekly-booking-forecasts`,
    )
  ).json();
  let fail = true;
  await page.route("**/weekly-booking-forecasts", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 500));
    if (fail)
      return route.fulfill({
        status: 503,
        json: { error: { code: "database_unavailable", message: "offline" } },
      });
    data.rows[0] = {
      ...data.rows[0],
      prediction: null,
      lower: null,
      upper: null,
      reason: "insufficient_history",
      interval_reason: null,
    };
    return route.fulfill({ status: 200, json: data });
  });
  await page.goto("/");
  await page
    .getByRole("button", { name: "Turnos semanales", exact: true })
    .click();
  await expect(
    page
      .getByRole("status")
      .filter({ hasText: "Calculando pronóstico semanal" }),
  ).toBeVisible();
  await expect(page.getByRole("alert")).toContainText(
    "No se pudo obtener el pronóstico semanal",
  );
  await expect(page.locator(".weekly-panel .lab-insight-card")).toHaveCount(0);
  fail = false;
  await page.getByRole("button", { name: "Volver a intentar" }).click();
  await expect(
    page.locator(".weekly-panel .lab-insight-card").nth(2),
  ).toContainText("No disponible");
  await expect(
    page.locator(".weekly-panel .lab-insight-card").nth(2),
  ).toContainText("Historial insuficiente");
  await expect(
    page.locator(".weekly-panel .lab-insight-card").nth(3),
  ).toContainText("No disponible");
});
