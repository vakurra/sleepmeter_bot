import { useState } from "react";
import styles from "../styles/PeriodSelector.module.css";
import { MonthPicker, type MonthValue } from "./MonthPicker";
import type { StatisticsPeriod } from "../types/api";

interface PeriodSelectorProps {
  period: StatisticsPeriod;
  monthValue: MonthValue;
  onPeriodChange: (period: StatisticsPeriod) => void;
  onMonthChange: (value: MonthValue) => void;
}

function shiftMonth(value: MonthValue, offset: number): MonthValue {
  const shifted = new Date(value.year, value.month - 1 + offset, 1);
  return { year: shifted.getFullYear(), month: shifted.getMonth() + 1 };
}

function isCurrentMonth(value: MonthValue): boolean {
  const now = new Date();
  return value.year === now.getFullYear() && value.month === now.getMonth() + 1;
}

export function PeriodSelector({
  period,
  monthValue,
  onPeriodChange,
  onMonthChange,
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
