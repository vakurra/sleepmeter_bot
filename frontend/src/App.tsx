import { useEffect, useState } from "react";
import { Brand } from "./components/Brand";
import { PeriodSelector } from "./components/PeriodSelector";
import { ProfileSettings } from "./components/ProfileSettings";
import { SleepCharts } from "./components/SleepCharts";
import { Summary } from "./components/Summary";
import { StatusMessage } from "./components/StatusMessage";
import { StreakIndicator } from "./components/StreakIndicator";
import { useProfile } from "./features/profile";
import { useStatistics } from "./features/statistics";
import { getTelegramWebApp } from "./shared/lib/telegram";
import type { StatisticsPeriod } from "./types/api";
import styles from "./styles/App.module.css";
import "./styles/tokens.css";

function localIsoDate(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

export function App() {
  const telegram = getTelegramWebApp();
  const now = new Date();
  const [period, setPeriod] = useState<StatisticsPeriod>("week");
  const [weekStart, setWeekStart] = useState(() => {
    const currentWeek = new Date();
    currentWeek.setHours(0, 0, 0, 0);
    currentWeek.setDate(currentWeek.getDate() - ((currentWeek.getDay() + 6) % 7));
    return localIsoDate(currentWeek);
  });
  const [month, setMonth] = useState({
    year: now.getFullYear(),
    month: now.getMonth() + 1,
  });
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
  } = useStatistics(period, month.year, month.month, weekStart);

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
        <div className={styles.profileHeading}>
          <h1>{profile?.first_name ?? (profileLoading ? "…" : "Somnus")}</h1>
          {profile && <StreakIndicator days={profile.streak_days} />}
        </div>
        {profile && <ProfileSettings profile={profile} onReload={reloadProfile} />}
      </header>

      <PeriodSelector
        period={period}
        monthValue={month}
        weekStart={weekStart}
        onPeriodChange={setPeriod}
        onMonthChange={setMonth}
        onWeekChange={setWeekStart}
      />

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
            periodDays={statistics.period_days}
          />
          <SleepCharts
            records={statistics.records}
            dark={dark}
            period={statistics.period}
            periodStart={statistics.period_start}
            periodEnd={statistics.period_end}
          />
        </>
      )}
    </main>
  );
}
