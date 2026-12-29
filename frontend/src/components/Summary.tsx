import styles from "../styles/Summary.module.css";
import appStyles from "../styles/App.module.css";
import { formatDuration } from "../shared/lib/format";

interface SummaryProps {
  averageDuration: number | null;
  averageRating: number | null;
  filledDays: number;
  periodDays: number;
}

export function Summary({
  averageDuration,
  averageRating,
  filledDays,
  periodDays,
}: SummaryProps) {
  return (
    <>
      <section className={styles.summary}>
        <div className={`${styles.summaryCard} ${appStyles.surfaceCard}`}>
          <span className={`${styles.cardIcon} ${styles.moonIcon}`} aria-hidden="true" />
          <span className={styles.summaryLabel}>Средний сон</span>
          <strong>{formatDuration(averageDuration)}</strong>
        </div>
        <div className={`${styles.summaryCard} ${appStyles.surfaceCard}`}>
          <span className={`${styles.cardIcon} ${styles.starsIcon}`} aria-hidden="true" />
          <span className={styles.summaryLabel}>Средняя оценка</span>
          <strong>{averageRating ?? "—"}</strong>
        </div>
      </section>
      <p className={`${styles.filledDays} ${appStyles.surfaceCard}`}>
        <span className={`${styles.cardIcon} ${styles.checklistIcon}`} aria-hidden="true" />
        Заполнено дней: <strong>{`${filledDays}/${periodDays}`}</strong>
      </p>
    </>
  );
}
