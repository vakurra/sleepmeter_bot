export function formatUtcOffset(offset: number): string {
  const moscowOffset = offset - 3;
  if (moscowOffset === 0) return "Москва";
  return `Мск ${moscowOffset > 0 ? "+" : ""}${moscowOffset}`;
}

export function formatDate(date: string): string {
  const [, month, day] = date.split("-");
  return `${day}.${month}`;
}

export function formatDuration(minutes: number | null): string {
  if (minutes === null) return "Нет данных";
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  return remainingMinutes === 0
    ? `${hours}ч`
    : `${hours}ч ${remainingMinutes}м`;
}

export function chartValueToTime(value: number): string {
  const totalMinutes = Math.round(value * 60);
  const hour = Math.floor(totalMinutes / 60) % 24;
  const minute = totalMinutes % 60;
  return `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
}

export function timeToChartValue(value: string): number {
  const [hour, minute] = value.split(":").map(Number);
  return hour + minute / 60 + (hour < 12 ? 24 : 0);
}
