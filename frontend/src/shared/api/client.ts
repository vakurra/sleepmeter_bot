import type {
  Profile,
  Statistics,
  StatisticsPeriod,
  UpdateProfileRequest,
} from "../../types/api";

interface TelegramWebApp {
  initData: string;
  colorScheme: "light" | "dark";
  ready(): void;
  expand(): void;
  onEvent(event: "themeChanged", callback: () => void): void;
  offEvent(event: "themeChanged", callback: () => void): void;
}

export class ApiError extends Error {
  readonly status: number | null;
  readonly detail: string;
  readonly retryable: boolean;

  constructor(status: number | null, detail: string, retryable: boolean) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.retryable = retryable;
  }
}

declare global {
  interface Window {
    Telegram: { WebApp: TelegramWebApp };
  }
}

const telegram = window.Telegram.WebApp;

function getApiHeaders(): HeadersInit {
  return {
    Authorization: `tma ${telegram.initData}`,
    "Content-Type": "application/json",
  };
}

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, milliseconds));
}

async function responseDetail(response: Response): Promise<string> {
  try {
    const body: unknown = await response.clone().json();
    if (typeof body === "object" && body !== null && "detail" in body) {
      const detail = body.detail;
      if (typeof detail === "string") return detail;
    }
  } catch {
    // Используем стандартное сообщение ниже, если ответ не JSON.
  }
  return response.statusText || "API request failed";
}

export async function apiRequest<T>(
  url: string,
  options: RequestInit = {},
): Promise<T> {
  const maxAttempts = 3;

  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          ...getApiHeaders(),
          ...options.headers,
        },
        cache: "no-store",
      });

      if (response.ok || response.status === 204) {
        if (response.status === 204) return undefined as T;
        return (await response.json()) as T;
      }

      const retryable = response.status >= 500 || response.status === 429;
      const detail = await responseDetail(response);
      if (!retryable || attempt === maxAttempts - 1) {
        throw new ApiError(response.status, detail, retryable);
      }
    } catch (error) {
      if (error instanceof ApiError) {
        if (!error.retryable || attempt === maxAttempts - 1) throw error;
      } else if (error instanceof DOMException && error.name === "AbortError") {
        throw error;
      } else if (attempt === maxAttempts - 1) {
        throw new ApiError(
          null,
          error instanceof Error ? error.message : "API request failed",
          true,
        );
      }
    }

    await delay(250 * (attempt + 1));
  }

  throw new ApiError(null, "API request failed", true);
}

export function getProfile(): Promise<Profile> {
  return apiRequest<Profile>("/api/profile");
}

export function getStatistics(
  period: StatisticsPeriod,
  year?: number,
  month?: number,
  weekStart?: string,
  signal?: AbortSignal,
): Promise<Statistics> {
  const params = new URLSearchParams({ period });
  if (period === "month" && year !== undefined && month !== undefined) {
    params.set("year", String(year));
    params.set("month", String(month));
  }
  if (period === "week" && weekStart) params.set("week_start", weekStart);
  return apiRequest<Statistics>(`/api/statistics?${params}`, { signal });
}

export function updateProfile(
  data: UpdateProfileRequest,
): Promise<{ ok: boolean }> {
  return apiRequest<{ ok: boolean }>("/api/profile", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}
