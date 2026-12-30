export function localTime(iso: string) {
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

export function reminder(iso: string, now: number) {
  const ms = Date.parse(iso) - now;
  if (ms < 0) return "Time passed · Check outcome";
  if (ms <= 3600000) return "Starts within an hour";
  if (ms <= 86400000) return "Within 24 hours";
  return "Upcoming";
}
