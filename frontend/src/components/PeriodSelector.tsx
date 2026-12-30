import { useState } from "react";
import styles from "../styles/PeriodSelector.module.css";
import { MonthPicker, type MonthValue } from "./MonthPicker";
import type { StatisticsPeriod } from "../types/api";

interface PeriodSelectorProps {
  period: StatisticsPeriod;
  monthValue: MonthValue;
  weekStart: string;
  onPeriodChange: (period: StatisticsPeriod) => void;
  onMonthChange: (value: MonthValue) => void;
  onWeekChange: (weekStart: string) => void;
}

function shiftMonth(value: MonthValue, offset: number): MonthValue {
  const shifted = new Date(value.year, value.month - 1 + offset, 1);
  return { year: shifted.getFullYear(), month: shifted.getMonth() + 1 };
}

function isCurrentMonth(value: MonthValue): boolean {
  const now = new Date();
  return value.year === now.getFullYear() && value.month === now.getMonth() + 1;
}

function toIsoDate(date: Date): string {
  return date.toISOString().slice(0, 10);
}

function shiftWeek(weekStart: string, offset: number): string {
  const date = new Date(`${weekStart}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + offset * 7);
  return toIsoDate(date);
}

function isCurrentWeek(weekStart: string): boolean {
  const now = new Date();
  const currentWeekStart = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
  currentWeekStart.setUTCDate(currentWeekStart.getUTCDate() - ((currentWeekStart.getUTCDay() + 6) % 7));
  return toIsoDate(currentWeekStart) === weekStart;
}

function formatWeekLabel(weekStart: string): string {
  const start = new Date(`${weekStart}T00:00:00Z`);
  const end = new Date(start);
  end.setUTCDate(end.getUTCDate() + 6);
  const formatter = new Intl.DateTimeFormat("ru-RU", {
    day: "numeric",
    month: "short",
  });
  return `${formatter.format(start)} — ${formatter.format(end)}`;
}

export function PeriodSelector({
  period,
  monthValue,
  weekStart,
  onPeriodChange,
  onMonthChange,
  onWeekChange,
}: PeriodSelectorProps) {
  const [monthPickerOpen, setMonthPickerOpen] = useState(false);

  const monthLabel = new Intl.DateTimeFormat("ru-RU", {
    month: "long",
    year: "numeric",
  }).format(new Date(monthValue.year, monthValue.month - 1, 1));

  return (
    <div className={styles.selectorGroup}>
      <div className={styles.periodSelector} data-period={period}>
        <div className={styles.periodIndicator} />
        <button
          className={styles.periodButton}
          type="button"
          onClick={() => onPeriodChange("week")}
        >
          Неделя
        </button>
        <button
          className={styles.periodButton}
          type="button"
          onClick={() => onPeriodChange("month")}
        >
          Месяц
        </button>
      </div>

      {period === "month" && (
        <div className={styles.monthSelector}>
          <button
            className={styles.monthButton}
            type="button"
            aria-label="Предыдущий месяц"
            onClick={() => onMonthChange(shiftMonth(monthValue, -1))}
          >
            ‹
          </button>
          <button
            className={styles.monthInput}
            type="button"
            aria-label="Месяц статистики"
            onClick={() => setMonthPickerOpen(true)}
          >
            {monthLabel}
          </button>
          <button
            className={styles.monthButton}
            type="button"
            aria-label="Следующий месяц"
            disabled={isCurrentMonth(monthValue)}
            onClick={() => onMonthChange(shiftMonth(monthValue, 1))}
          >
            ›
          </button>
        </div>
      )}
      {period === "week" && (
        <div className={styles.monthSelector}>
          <button
            className={styles.monthButton}
            type="button"
            aria-label="Предыдущая неделя"
            onClick={() => onWeekChange(shiftWeek(weekStart, -1))}
          >
            ‹
          </button>
          <div className={styles.weekLabel}>{formatWeekLabel(weekStart)}</div>
          <button
            className={styles.monthButton}
            type="button"
            aria-label="Следующая неделя"
            disabled={isCurrentWeek(weekStart)}
            onClick={() => onWeekChange(shiftWeek(weekStart, 1))}
          >
            ›
          </button>
        </div>
      )}
      <MonthPicker
        value={monthValue}
        open={monthPickerOpen}
        onClose={() => setMonthPickerOpen(false)}
        onApply={(value) => {
          onMonthChange(value);
          setMonthPickerOpen(false);
        }}
      />
    </div>
  );
}
