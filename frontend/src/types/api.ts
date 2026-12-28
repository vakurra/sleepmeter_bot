export interface Profile {
  first_name: string | null;
  username: string | null;
  utc_offset: number;
  reminder_time: string;
  notifications_enabled: boolean;
  streak_days: number;
}

export interface SleepRecord {
  date: string;
  sleep_start: string;
  sleep_end: string;
  sleep_duration: number;
  sleep_rating: number;
}

export type StatisticsPeriod = "week" | "month";

export interface Statistics {
  period_days: number;
  period: StatisticsPeriod;
  period_start: string;
  period_end: string;
  filled_days: number;
  average_duration: number | null;
  average_rating: number | null;
  records: SleepRecord[];
}

export interface UpdateProfileRequest {
  utc_offset?: number;
  reminder_time?: string;
  notifications_enabled?: boolean;
}
