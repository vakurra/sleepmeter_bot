import { useCallback, useEffect, useRef, useState } from "react";
import { getStatistics } from "../../shared/api/client";
import type { Statistics } from "../../types/api";

export function useStatistics(days: 7 | 30) {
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
      setStatistics(await getStatistics(days, controller.signal));
    } catch (loadError) {
      if (loadError instanceof DOMException && loadError.name === "AbortError") return;
      setError(loadError);
    } finally {
      if (requestController.current === controller) {
        requestController.current = null;
        setLoading(false);
      }
    }
  }, [days]);

  useEffect(() => {
    void reload();
    return () => requestController.current?.abort();
  }, [reload]);

  return { statistics, error, loading, reload };
}
