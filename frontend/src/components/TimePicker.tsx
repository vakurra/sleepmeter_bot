import { useEffect, useMemo, useRef, useState } from "react";
import styles from "../styles/TimePicker.module.css";
import appStyles from "../styles/App.module.css";
import { WheelPicker, WHEEL_ITEM_HEIGHT } from "./WheelPicker";

interface TimePickerProps {
  value: string;
  open: boolean;
  onClose: () => void;
  onSave: (value: string) => Promise<boolean>;
}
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
      hoursRef.current?.scrollTo({ top: nextHour * WHEEL_ITEM_HEIGHT });
      minutesRef.current?.scrollTo({ top: nextMinute * WHEEL_ITEM_HEIGHT });
    });
  }, [open, value]);

  const selectedTime = useMemo(
    () => `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
    [hour, minute],
  );

  if (!open) return null;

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
          <WheelPicker
            ref={hoursRef}
            values={Array.from({ length: 24 }, (_, index) => String(index).padStart(2, "0"))}
            selectedIndex={hour}
            onChange={setHour}
          />
          <div className={styles.separator}>:</div>
          <WheelPicker
            ref={minutesRef}
            values={Array.from({ length: 60 }, (_, index) => String(index).padStart(2, "0"))}
            selectedIndex={minute}
            onChange={setMinute}
          />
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
