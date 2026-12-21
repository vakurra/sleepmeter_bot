import { forwardRef, type UIEvent, useEffect, useMemo, useRef, useState } from "react";
import styles from "../styles/TimePicker.module.css";
import appStyles from "../styles/App.module.css";

interface TimePickerProps {
  value: string;
  open: boolean;
  onClose: () => void;
  onSave: (value: string) => Promise<boolean>;
}

const ITEM_HEIGHT = 44;

export function TimePicker({ value, open, onClose, onSave }: TimePickerProps) {
  const [hour, setHour] = useState(Number(value.split(":")[0]));
  const [minute, setMinute] = useState(Number(value.split(":")[1]));
  const [saving, setSaving] = useState(false);
  const hoursRef = useRef<HTMLDivElement>(null);
  const minutesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const [nextHour, nextMinute] = value.split(":").map(Number);
    setHour(nextHour);
    setMinute(nextMinute);
    requestAnimationFrame(() => {
      hoursRef.current?.scrollTo({ top: nextHour * ITEM_HEIGHT });
      minutesRef.current?.scrollTo({ top: nextMinute * ITEM_HEIGHT });
    });
  }, [open, value]);

  const selectedTime = useMemo(
    () => `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
    [hour, minute],
  );

  if (!open) return null;

  const updateSelection = (
    event: UIEvent<HTMLDivElement>,
    setter: (value: number) => void,
    valuesCount: number,
  ) => {
    const next = Math.min(
      valuesCount - 1,
      Math.max(0, Math.round(event.currentTarget.scrollTop / ITEM_HEIGHT)),
    );
    setter(next);
  };

  const save = async () => {
    setSaving(true);
    try {
      if (await onSave(selectedTime)) onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={styles.timePickerOverlay} onClick={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <div className={`${styles.timePicker} ${appStyles.glass}`}>
        <div className={styles.timePickerTitle}>Время уведомлений</div>
        <div className={styles.timePickerBody}>
          <div className={styles.timePickerSelection} />
          <Wheel ref={hoursRef} values={Array.from({ length: 24 }, (_, index) => index)} selected={hour} onScroll={(event) => updateSelection(event, setHour, 24)} />
          <div className={styles.separator}>:</div>
          <Wheel ref={minutesRef} values={Array.from({ length: 60 }, (_, index) => index)} selected={minute} onScroll={(event) => updateSelection(event, setMinute, 60)} />
        </div>
        <div className={styles.timePickerButtons}>
          <button type="button" onClick={onClose}>Отмена</button>
          <button type="button" onClick={() => void save()} disabled={saving}>
            {saving ? "Сохранение…" : "Сохранить"}
          </button>
        </div>
      </div>
    </div>
  );
}

interface WheelProps {
  values: number[];
  selected: number;
  onScroll: (event: UIEvent<HTMLDivElement>) => void;
}

const Wheel = forwardRef<HTMLDivElement, WheelProps>(({ values, selected, onScroll }, ref) => (
  <div className={styles.wheel} ref={ref} onScroll={onScroll}>
    {values.map((item) => {
      const distance = Math.abs(item - selected);
      const className = `${styles.wheelItem} ${distance === 0 ? styles.wheelItemSelected : distance === 1 ? styles.wheelItemNear : ""}`;
      return <div className={className} key={item}>{String(item).padStart(2, "0")}</div>;
    })}
  </div>
));

