import styles from "../styles/App.module.css";

export function Brand() {
  return (
    <p className={`${styles.brand} ${styles.glass}`} aria-label="Somnus">
      {"SOMNUS".split("").map((letter) => <span key={letter}>{letter}</span>)}
    </p>
  );
}
