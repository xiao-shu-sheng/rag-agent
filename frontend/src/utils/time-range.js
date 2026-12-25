export const rangeOptions = [
  { value: "today", label: "当天" }, { value: "week", label: "一周" },
  { value: "month", label: "当月" }, { value: "half", label: "半年" },
];

export function timeRange(preset = "today", now = new Date()) {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const end = new Date(start);
  end.setDate(end.getDate() + 1);
  if (preset === "week") start.setDate(start.getDate() - 6);
  if (preset === "month") start.setDate(1);
  if (preset === "half") { start.setDate(1); start.setMonth(start.getMonth() - 5); }
  return { start: start.toISOString(), end: end.toISOString() };
}

export function rangeToDates(range) {
  if (!range?.start || !range?.end) return null;
  const dates = [new Date(range.start), new Date(range.end)];
  return dates.every(date => !Number.isNaN(date.getTime())) ? dates : null;
}

export function datesToRange(dates) {
  if (!Array.isArray(dates) || dates.length !== 2 ||
      !dates.every(date => date instanceof Date && !Number.isNaN(date.getTime())) ||
      dates[1] <= dates[0]) return null;
  return { start: dates[0].toISOString(), end: dates[1].toISOString() };
}
