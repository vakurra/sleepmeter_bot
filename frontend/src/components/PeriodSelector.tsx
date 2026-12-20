import styles from "../styles/PeriodSelector.module.css";

interface PeriodSelectorProps {
  days: 7 | 30;
  onChange: (days: 7 | 30) => void;
}

export function PeriodSelector({ days, onChange }: PeriodSelectorProps) {
  return (
    <div className={styles.periodSelector} data-period={days}>
      <div className={styles.periodIndicator} />
      {[7, 30].map((period) => (
        <button
          className={styles.periodButton}
          key={period}
          type="button"
          onClick={() => onChange(period as 7 | 30)}
        >
          {period} дней
        </button>
      ))}
    </div>
  );
}
