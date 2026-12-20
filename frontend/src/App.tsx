import { useEffect, useState } from "react";
import { Brand } from "./components/Brand";
import { PeriodSelector } from "./components/PeriodSelector";
import { ProfileSettings } from "./components/ProfileSettings";
import { SleepCharts } from "./components/SleepCharts";
import { Summary } from "./components/Summary";
import { StatusMessage } from "./components/StatusMessage";
import { useProfile } from "./features/profile";
import { useStatistics } from "./features/statistics";
import { getTelegramWebApp } from "./shared/lib/telegram";
import styles from "./styles/App.module.css";
import "./styles/tokens.css";

export function App() {
  const telegram = getTelegramWebApp();
  const [days, setDays] = useState<7 | 30>(7);
  const [dark, setDark] = useState(telegram.colorScheme === "dark");
  const {
    profile,
    error: profileError,
    loading: profileLoading,
    reload: reloadProfile,
  } = useProfile();
  const {
    statistics,
    error: statisticsError,
    loading: statisticsLoading,
    reload: reloadStatistics,
  } = useStatistics(days);

  useEffect(() => {
    telegram.ready();
    telegram.expand();
    const onThemeChanged = () => setDark(telegram.colorScheme === "dark");
    telegram.onEvent("themeChanged", onThemeChanged);
    return () => telegram.offEvent("themeChanged", onThemeChanged);
  }, [telegram]);

  useEffect(() => {
    document.body.classList.toggle("dark", dark);
    return () => document.body.classList.remove("dark");
  }, [dark]);

  return (
    <main className={styles.app}>
      <header className={styles.profile}>
        <Brand />
        <h1>{profile?.first_name ?? (profileLoading ? "…" : "Somnus")}</h1>
        {profile && <ProfileSettings profile={profile} onReload={reloadProfile} />}
      </header>

      <PeriodSelector days={days} onChange={setDays} />

      {Boolean(profileError) && (
        <StatusMessage
          message="Не удалось загрузить профиль."
          actionLabel="Повторить"
          onAction={() => void reloadProfile()}
        />
      )}

      {statisticsLoading && !statistics && (
        <StatusMessage message="Загружаем статистику…" />
      )}

      {Boolean(statisticsError) && (
        <StatusMessage
          message="Не удалось загрузить статистику."
          actionLabel="Повторить"
          onAction={() => void reloadStatistics()}
        />
      )}

      {statistics && !statisticsError && (
        <>
          <Summary
            averageDuration={statistics.average_duration}
            averageRating={statistics.average_rating}
            filledDays={statistics.filled_days}
            periodDays={days}
          />
          <SleepCharts records={statistics.records} dark={dark} />
        </>
      )}
    </main>
  );
}
