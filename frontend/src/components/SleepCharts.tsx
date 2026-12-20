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
import { chartValueToTime, formatDate, formatDuration, timeToChartValue } from "../shared/lib/format";
import type { SleepRecord } from "../types/api";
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

function baseOptions(text: string, grid: string) {
  return {
    responsive: true,
    animation: { duration: 450, easing: "easeOutQuart" as const },
    plugins: { legend: { display: false } },
    scales: {
      x: { ticks: { color: text, autoSkip: true, maxTicksLimit: 7 }, grid: { color: grid } },
      y: { afterFit: (scale: { width: number }) => { scale.width = Y_AXIS_WIDTH; }, ticks: { color: text }, grid: { color: grid } },
    },
  };
}

export function SleepCharts({ records, dark }: SleepChartsProps) {
  const startRef = useRef<HTMLCanvasElement>(null);
  const durationRef = useRef<HTMLCanvasElement>(null);
  const ratingRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const chartColors = colors(dark);
    const labels = records.map((record) => formatDate(record.date));
    const charts: Chart[] = [];

    if (startRef.current) {
      const config: ChartConfiguration<"line"> = {
        type: "line",
        data: {
          labels,
          datasets: [{
            data: records.map((record) => timeToChartValue(record.sleep_start)),
            borderColor: chartColors.accent,
            backgroundColor: chartColors.accent,
            pointBackgroundColor: chartColors.accent,
            pointBorderColor: chartColors.accent,
            tension: 0.3,
            pointRadius: 4,
            pointHoverRadius: 7,
            pointHitRadius: 16,
          }],
        },
        options: {
          ...baseOptions(chartColors.text, chartColors.grid),
          interaction: { mode: "nearest", intersect: false },
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (context) => chartValueToTime(Number(context.raw)) } },
          },
          scales: {
            ...baseOptions(chartColors.text, chartColors.grid).scales,
            y: {
              ...baseOptions(chartColors.text, chartColors.grid).scales.y,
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
            data: records.map((record) => record.sleep_duration),
            backgroundColor: (context) => gradient(context, chartColors.accent, chartColors.accentDeep),
            borderRadius: 6,
            borderSkipped: false,
          }],
        },
        options: {
          ...baseOptions(chartColors.text, chartColors.grid),
          interaction: { mode: "nearest", intersect: false },
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (context) => formatDuration(Number(context.raw)) } },
          },
          scales: {
            ...baseOptions(chartColors.text, chartColors.grid).scales,
            y: { ...baseOptions(chartColors.text, chartColors.grid).scales.y, min: 120, ticks: { color: chartColors.text, callback: (value) => `${Math.floor(Number(value) / 60)}ч` } },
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
            data: records.map((record) => record.sleep_rating),
            backgroundColor: (context) => gradient(context, chartColors.accent, chartColors.accentDeep),
            borderRadius: 6,
          }],
        },
        options: {
          ...baseOptions(chartColors.text, chartColors.grid),
          scales: {
            ...baseOptions(chartColors.text, chartColors.grid).scales,
            y: { ...baseOptions(chartColors.text, chartColors.grid).scales.y, min: 0, max: 5, ticks: { stepSize: 1, color: chartColors.text } },
            x: { ...baseOptions(chartColors.text, chartColors.grid).scales.x, grid: { display: false } },
          },
        },
      };
      charts.push(new Chart(ratingRef.current, config));
    }

    return () => charts.forEach((chart) => chart.destroy());
  }, [dark, records]);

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
