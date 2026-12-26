import { useEffect, useMemo, useRef, useState } from "react";
import appStyles from "../styles/App.module.css";
import pickerStyles from "../styles/TimePicker.module.css";
import styles from "../styles/MonthPicker.module.css";
import { WheelPicker, WHEEL_ITEM_HEIGHT } from "./WheelPicker";

export interface MonthValue {
  year: number;
  month: number;
}

interface MonthPickerProps {
  value: MonthValue;
  open: boolean;
  onClose: () => void;
  onApply: (value: MonthValue) => void;
}

const FIRST_YEAR = 1970;
const MONTH_NAMES = [
  "Январь",
  "Февраль",
  "Март",
  "Апрель",
  "Май",
  "Июнь",
  "Июль",
  "Август",
  "Сентябрь",
  "Октябрь",
  "Ноябрь",
  "Декабрь",
];

function maximumMonth(year: number, currentYear: number, currentMonth: number): number {
  return year === currentYear ? currentMonth : 12;
}

export function MonthPicker({ value, open, onClose, onApply }: MonthPickerProps) {
  const now = new Date();
  const currentYear = now.getFullYear();
  const currentMonth = now.getMonth() + 1;
  const years = useMemo(
    () => Array.from({ length: currentYear - FIRST_YEAR + 1 }, (_, index) => String(currentYear - index)),
    [currentYear],
  );
  const [draft, setDraft] = useState(value);
  const monthRef = useRef<HTMLDivElement>(null);
  const yearRef = useRef<HTMLDivElement>(null);

  const availableMonths = MONTH_NAMES.slice(
    0,
    maximumMonth(draft.year, currentYear, currentMonth),
  );
  const yearIndex = Math.max(0, currentYear - draft.year);
  const monthIndex = Math.max(0, Math.min(availableMonths.length - 1, draft.month - 1));

  useEffect(() => {
    if (open) setDraft(value);
  }, [open, value]);

  useEffect(() => {
    if (!open) return;
    const frame = requestAnimationFrame(() => {
      const selectedMonth = Math.max(
        0,
        Math.min(
          maximumMonth(value.year, currentYear, currentMonth) - 1,
          value.month - 1,
        ),
      );
      monthRef.current?.scrollTo({ top: selectedMonth * WHEEL_ITEM_HEIGHT });
      yearRef.current?.scrollTo({
        top: Math.max(0, currentYear - value.year) * WHEEL_ITEM_HEIGHT,
      });
    });
    return () => cancelAnimationFrame(frame);
  }, [currentMonth, currentYear, open, value]);

  if (!open) return null;

  return (
    <div
      className={pickerStyles.timePickerOverlay}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className={`${pickerStyles.timePicker} ${appStyles.glass}`}>
        <div className={pickerStyles.timePickerTitle}>Выбор месяца</div>
        <div className={pickerStyles.timePickerBody}>
          <div className={pickerStyles.timePickerSelection} />
          <WheelPicker
            ref={monthRef}
            className={styles.monthWheel}
            values={availableMonths}
            selectedIndex={monthIndex}
            onChange={(index) => setDraft((current) => ({ ...current, month: index + 1 }))}
          />
          <WheelPicker
            ref={yearRef}
            className={styles.yearWheel}
            values={years}
            selectedIndex={yearIndex}
            onChange={(index) => {
              const nextYear = Number(years[index]);
              const nextMonth = Math.min(
                draft.month,
                maximumMonth(nextYear, currentYear, currentMonth),
              );
              setDraft((current) => ({
                year: nextYear,
                month: nextMonth,
              }));
              if (nextMonth !== draft.month) {
                requestAnimationFrame(() => {
                  monthRef.current?.scrollTo({
                    top: (nextMonth - 1) * WHEEL_ITEM_HEIGHT,
                  });
                });
              }
            }}
          />
        </div>
        <div className={pickerStyles.timePickerButtons}>
          <button type="button" onClick={onClose}>Отмена</button>
          <button type="button" onClick={() => onApply({ year: draft.year, month: monthIndex + 1 })}>
            Применить
          </button>
        </div>
      </div>
    </div>
  );
}
