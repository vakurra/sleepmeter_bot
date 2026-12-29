import { useEffect, useRef, type RefObject } from "react";
import {
  BarController,
  BarElement,
  CategoryScale,
  Chart,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
  type ChartConfiguration,
  type ScriptableContext,
} from "chart.js";
import { chartValueToTime, formatDuration, timeToChartValue } from "../shared/lib/format";
import type { SleepRecord, StatisticsPeriod } from "../types/api";
import styles from "../styles/SleepCharts.module.css";
import appStyles from "../styles/App.module.css";

Chart.register(
  BarController,
  BarElement,
  CategoryScale,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
);

interface SleepChartsProps {
  records: SleepRecord[];
  dark: boolean;
  period: StatisticsPeriod;
  periodStart: string;
  periodEnd: string;
}

const Y_AXIS_WIDTH = 42;

function colors(dark: boolean) {
  return {
    text: dark ? "#8291a9" : "#718096",
    grid: dark ? "rgba(184, 211, 240, 0.08)" : "rgba(23, 37, 58, 0.08)",
    accent: dark ? "#70b7ff" : "#4f91df",
    accentDeep: dark ? "#376fae" : "#356fb6",
  };
}

function gradient(context: ScriptableContext<"bar">, accent: string, accentDeep: string) {
  const { chart } = context;
  if (!chart.chartArea) return accent;
  const value = chart.ctx.createLinearGradient(0, chart.chartArea.top, 0, chart.chartArea.bottom);
  value.addColorStop(0, accent);
  value.addColorStop(1, accentDeep);
  return value;
}

function calendarDates(start: string, end: string): string[] {
  const startDate = new Date(`${start}T00:00:00Z`);
  const endDate = new Date(`${end}T00:00:00Z`);
  const dates: string[] = [];

  for (
    const date = new Date(startDate);
    date <= endDate;
    date.setUTCDate(date.getUTCDate() + 1)
  ) {
    dates.push(date.toISOString().slice(0, 10));
  }

  return dates;
}

function calendarLabels(dates: string[], period: StatisticsPeriod): string[] {
  if (period === "month") {
    return dates.map((date) => {
      const [, month, day] = date.split("-");
      return `${day}.${month}`;
    });
  }

  const weekdayLabels = ["Вс", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб"];
  return dates.map((date) => weekdayLabels[new Date(`${date}T00:00:00Z`).getUTCDay()]);
}

function valuesByCalendarDate<T>(
  dates: string[],
  records: SleepRecord[],
  getValue: (record: SleepRecord) => T,
): (T | null)[] {
  const recordsByDate = new Map(records.map((record) => [record.date, record]));
  return dates.map((date) => {
    const record = recordsByDate.get(date);
    return record ? getValue(record) : null;
  });
}

function baseOptions(
  text: string,
  grid: string,
  labels: string[],
  period: StatisticsPeriod,
  sparseXGrid = false,
) {
  const xGridColor = sparseXGrid
    ? (context: { index: number }) => {
        if (period !== "month") return grid;
        const isEveryThirdDay = context.index % 3 === 0;
        const isLastDay = context.index === labels.length - 1;
        return isEveryThirdDay || isLastDay ? grid : "transparent";
      }
    : grid;

  return {
    responsive: true,
    animation: { duration: 450, easing: "easeOutQuart" as const },
    plugins: { legend: { display: false } },
    scales: {
      x: {
        ticks: {
          color: text,
          autoSkip: false,
          callback: (_value: string | number, index: number) => {
            if (period === "month") {
              const isEveryThirdDay = index % 3 === 0;
              const isLastDay = index === labels.length - 1;

              return isEveryThirdDay || isLastDay ? labels[index] : "";
            }

            return labels[index];
          },
        },
        grid: { color: xGridColor },
      },
      y: { type: "linear" as const, afterFit: (scale: { width: number }) => { scale.width = Y_AXIS_WIDTH; }, ticks: { color: text }, grid: { color: grid } },
    },
  };
}

export function SleepCharts({ records, dark, period, periodStart, periodEnd }: SleepChartsProps) {
  const startRef = useRef<HTMLCanvasElement>(null);
  const durationRef = useRef<HTMLCanvasElement>(null);
  const ratingRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const chartColors = colors(dark);
    const dates = calendarDates(periodStart, periodEnd);
    const labels = calendarLabels(dates, period);
    const startValues = valuesByCalendarDate(
      dates,
      records,
      (record) => timeToChartValue(record.sleep_start),
    );
    const durationValues = valuesByCalendarDate(
      dates,
      records,
      (record) => record.sleep_duration,
    );
    const ratingValues = valuesByCalendarDate(
      dates,
      records,
      (record) => record.sleep_rating,
    );
    const charts: Chart[] = [];

    if (startRef.current) {
      const config: ChartConfiguration<"line"> = {
        type: "line",
        data: {
          labels,
          datasets: [{
            data: startValues,
            borderColor: chartColors.accent,
            backgroundColor: chartColors.accent,
            pointBackgroundColor: chartColors.accent,
            pointBorderColor: chartColors.accent,
            tension: 0.3,
            pointRadius: 4,
            pointHoverRadius: 7,
            pointHitRadius: 16,
            spanGaps: false,
          }],
        },
        options: {
          ...baseOptions(chartColors.text, chartColors.grid, labels, period, true),
          interaction: { mode: "nearest", intersect: false },
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (context) => chartValueToTime(Number(context.raw)) } },
          },
          scales: {
            ...baseOptions(chartColors.text, chartColors.grid, labels, period, true).scales,
            y: {
              ...baseOptions(chartColors.text, chartColors.grid, labels, period, true).scales.y,
              ticks: { color: chartColors.text, callback: (value) => chartValueToTime(Number(value)) },
            },
          },
        },
      };
      charts.push(new Chart(startRef.current, config));
    }

    if (durationRef.current) {
      const config: ChartConfiguration<"bar"> = {
        type: "bar",
        data: {
          labels,
          datasets: [{
            data: durationValues,
            backgroundColor: (context) => gradient(context, chartColors.accent, chartColors.accentDeep),
            borderRadius: 6,
            borderSkipped: "bottom",
          }],
        },
        options: {
          ...baseOptions(chartColors.text, chartColors.grid, labels, period, true),
          interaction: { mode: "nearest", intersect: false },
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (context) => formatDuration(Number(context.raw)) } },
          },
          scales: {
            ...baseOptions(chartColors.text, chartColors.grid, labels, period, true).scales,
            y: { ...baseOptions(chartColors.text, chartColors.grid, labels, period, true).scales.y, min: 0, ticks: { color: chartColors.text, stepSize: 60, callback: (value) => `${Math.floor(Number(value) / 60)}ч` } },
          },
        },
      };
      charts.push(new Chart(durationRef.current, config));
    }

    if (ratingRef.current) {
      const config: ChartConfiguration<"bar"> = {
        type: "bar",
        data: {
          labels,
          datasets: [{
            data: ratingValues,
            backgroundColor: (context) => gradient(context, chartColors.accent, chartColors.accentDeep),
            borderRadius: 6,
            borderSkipped: "bottom",
          }],
        },
        options: {
          ...baseOptions(chartColors.text, chartColors.grid, labels, period),
          scales: {
            ...baseOptions(chartColors.text, chartColors.grid, labels, period).scales,
            y: { ...baseOptions(chartColors.text, chartColors.grid, labels, period).scales.y, min: 0, max: 5, ticks: { stepSize: 1, color: chartColors.text } },
            x: { ...baseOptions(chartColors.text, chartColors.grid, labels, period).scales.x, grid: { display: false } },
          },
        },
      };
      charts.push(new Chart(ratingRef.current, config));
    }

    return () => charts.forEach((chart) => chart.destroy());
  }, [dark, period, periodEnd, periodStart, records]);

  return (
    <>
      <ChartSection title="Время отбоя" canvasRef={startRef} />
      <ChartSection title="Продолжительность сна" canvasRef={durationRef} />
      <ChartSection title="Качество сна" canvasRef={ratingRef} />
    </>
  );
}

function ChartSection({ title, canvasRef }: { title: string; canvasRef: RefObject<HTMLCanvasElement> }) {
  return <section className={`${styles.chartSection} ${appStyles.surfaceCard}`}><h2>{title}</h2><canvas ref={canvasRef} /></section>;
}
