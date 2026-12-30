import { useCallback, useEffect, useRef, useState } from "react";
import { getStatistics } from "../../shared/api/client";
import type { Statistics, StatisticsPeriod } from "../../types/api";

export function useStatistics(
  period: StatisticsPeriod,
  year: number,
  month: number,
  weekStart: string,
) {
  const [statistics, setStatistics] = useState<Statistics | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  const requestController = useRef<AbortController | null>(null);

  const reload = useCallback(async () => {
    requestController.current?.abort();
    const controller = new AbortController();
    requestController.current = controller;
    setError(null);
    setLoading(true);

    try {
      setStatistics(
        await getStatistics(
          period,
          period === "month" ? year : undefined,
          period === "month" ? month : undefined,
          period === "week" && !isCurrentWeek(weekStart) ? weekStart : undefined,
          controller.signal,
        ),
      );
    } catch (loadError) {
      if (loadError instanceof DOMException && loadError.name === "AbortError") return;
      setError(loadError);
    } finally {
      if (requestController.current === controller) {
        requestController.current = null;
        setLoading(false);
      }
    }
  }, [month, period, weekStart, year]);

  useEffect(() => {
    void reload();
    return () => requestController.current?.abort();
  }, [reload]);

  return { statistics, error, loading, reload };
}

function isCurrentWeek(weekStart: string): boolean {
  const now = new Date();
  const currentWeekStart = new Date(now);
  currentWeekStart.setHours(0, 0, 0, 0);
  currentWeekStart.setDate(currentWeekStart.getDate() - ((currentWeekStart.getDay() + 6) % 7));
  const currentWeekIso = `${currentWeekStart.getFullYear()}-${String(currentWeekStart.getMonth() + 1).padStart(2, "0")}-${String(currentWeekStart.getDate()).padStart(2, "0")}`;
  return currentWeekIso === weekStart;
}
