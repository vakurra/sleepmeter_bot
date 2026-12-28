import styles from "../styles/StreakIndicator.module.css";

interface StreakIndicatorProps {
  days: number;
}

function daysLabel(days: number): string {
  const remainderTen = days % 10;
  const remainderHundred = days % 100;
  if (remainderTen === 1 && remainderHundred !== 11) return "день";
  if (
    remainderTen >= 2 &&
    remainderTen <= 4 &&
    (remainderHundred < 10 || remainderHundred >= 20)
  ) {
    return "дня";
  }
  return "дней";
}

export function StreakIndicator({ days }: StreakIndicatorProps) {
  const progress = Math.min(Math.max(days, 0), 7) / 7;

  return (
    <div
      className={styles.streak}
      role="img"
      aria-label={`Серия: ${days} ${daysLabel(days)} подряд`}
    >
      <svg className={styles.streakChart} viewBox="0 0 120 96" aria-hidden="true">
        <path className={styles.streakOutline} d="M24 78 A42 42 0 1 1 96 78" />
        <path className={styles.streakTrack} d="M24 78 A42 42 0 1 1 96 78" />
        <path
          className={styles.streakProgress}
          d="M24 78 A42 42 0 1 1 96 78"
          pathLength="100"
          strokeDasharray="100"
          strokeDashoffset={100 - progress * 100}
        />
      </svg>
      <span className={styles.streakValue}>{days}</span>
      <span className={styles.streakLabel}>{daysLabel(days)}<br />подряд</span>
    </div>
  );
}
