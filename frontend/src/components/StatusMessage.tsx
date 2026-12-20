import styles from "../styles/StatusMessage.module.css";

interface StatusMessageProps {
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function StatusMessage({ message, actionLabel, onAction }: StatusMessageProps) {
  return (
    <div className={styles.statusMessage} role="status" aria-live="polite">
      <span>{message}</span>
      {actionLabel && onAction && (
        <button type="button" onClick={onAction}>{actionLabel}</button>
      )}
    </div>
  );
}
