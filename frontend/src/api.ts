import { z } from "zod";

const configSchema = z.object({
  start_date: z.string(),
  end_date: z.string(),
  seed: z.number(),
  booking_probability: z.number(),
  no_show_probability: z.number(),
  cancellation_probability: z.number(),
  absence_probability: z.number(),
  reschedule_probability: z.number(),
});
const provenanceSchema = z.object({
  dataset_id: z.string(),
  origin: z.literal("synthetic"),
  generator_version: z.string(),
  config: configSchema,
});
const nullableNumber = z.number().nullable();
export const datasetSchema = z.object({
  dataset: provenanceSchema,
  specialties: z.array(z.string()),
  start_date: z.string(),
  end_date: z.string(),
});
const rowSchema = z.object({
  specialty: z.string(),
  booked: z.number(),
  attended: z.number(),
  no_show: z.number(),
  canceled: z.number(),
  rescheduled: z.number(),
  unresolved: z.number(),
  capacity_minutes: z.number(),
  booked_minutes: z.number(),
  attended_rate: nullableNumber,
  no_show_rate: nullableNumber,
  canceled_rate: nullableNumber,
  rescheduled_rate: nullableNumber,
  utilization: nullableNumber,
});
const dailySchema = rowSchema.extend({ date: z.string() });
const timelineSchema = z.object({
  date: z.string(),
  booked: z.number(),
  no_show: z.number(),
});
export const metricsSchema = z.object({
  dataset: provenanceSchema,
  rows: z.array(dailySchema),
  summary: z.array(rowSchema),
  timeline: z.array(timelineSchema),
  totals: z.object({
    booked: z.number(),
    no_show_rate: nullableNumber,
    utilization: nullableNumber,
  }),
});
export const forecastSchema = z.object({
  dataset: provenanceSchema,
  cutoff: z.string(),
  rows: z.array(
    z.object({
      date: z.string(),
      specialty: z.string(),
      booked: z.number(),
      prediction: nullableNumber,
      lower: nullableNumber,
      upper: nullableNumber,
      reason: z.string().nullable(),
    }),
  ),
});
export const evaluationSchema = z.object({
  dataset: provenanceSchema,
  selected_model: z.enum(["baseline", "alternative"]),
  training_end_exclusive: z.string(),
  calibration_end_exclusive: z.string(),
  rows: z.array(
    z.object({
      specialty: z.string(),
      specialty_days: z.number(),
      bookings: z.number(),
      baseline_mae: nullableNumber,
      alternative_mae: nullableNumber,
      signed_error: nullableNumber,
      interval_days: z.number(),
      coverage: nullableNumber,
      interval_width: nullableNumber,
      canceled: z.number(),
      rescheduled: z.number(),
    }),
  ),
});
export type Dataset = z.infer<typeof datasetSchema>;
export type Metrics = z.infer<typeof metricsSchema>;
export type Forecast = z.infer<typeof forecastSchema>;
export type Evaluation = z.infer<typeof evaluationSchema>;

export class ApiError extends Error {
  constructor(public code: string) {
    super(code);
  }
}

export async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  signal: AbortSignal,
  init?: RequestInit,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, { ...init, signal });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError("api_unavailable");
  }
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new ApiError("invalid_response");
  }
  if (!response.ok) {
    const error = z
      .object({ error: z.object({ code: z.string() }) })
      .safeParse(body);
    throw new ApiError(
      error.success ? error.data.error.code : "api_unavailable",
    );
  }
  const parsed = schema.safeParse(body);
  if (!parsed.success) throw new ApiError("invalid_response");
  return parsed.data;
}

async function datasetRequest<T extends { dataset: { dataset_id: string } }>(
  id: string,
  path: string,
  schema: z.ZodType<T>,
  signal: AbortSignal,
): Promise<T> {
  const data = await request(path, schema, signal);
  if (data.dataset.dataset_id !== id) throw new ApiError("invalid_response");
  return data;
}

export const api = {
  dataset: async (seed: number, signal: AbortSignal) => {
    const data = await request("/datasets", datasetSchema, signal, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ seed }),
    });
    if (data.dataset.config.seed !== seed)
      throw new ApiError("invalid_response");
    return data;
  },
  metrics: (id: string, signal: AbortSignal, params?: URLSearchParams) =>
    datasetRequest(
      id,
      `/datasets/${encodeURIComponent(id)}/metrics${params ? `?${params}` : ""}`,
      metricsSchema,
      signal,
    ),
  evaluation: (id: string, signal: AbortSignal) =>
    datasetRequest(
      id,
      `/datasets/${encodeURIComponent(id)}/evaluation`,
      evaluationSchema,
      signal,
    ),
  forecast: (
    id: string,
    date: string,
    specialties: string[],
    signal: AbortSignal,
  ) => {
    const params = new URLSearchParams({ date });
    specialties.forEach((value) => params.append("specialty", value));
    return datasetRequest(
      id,
      `/datasets/${encodeURIComponent(id)}/forecasts?${params}`,
      forecastSchema,
      signal,
    );
  },
};
