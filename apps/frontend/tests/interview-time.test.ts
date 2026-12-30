import { expect, it } from "vitest";
import { localTime, reminder } from "../src/app/login/interview-time";

it("round trips the device clock and handles reminder boundaries", () => {
  const clock = "2030-05-02T09:30";
  const iso = new Date(clock).toISOString();
  const start = Date.parse(iso);
  expect(localTime(iso)).toBe(clock);
  expect(reminder(iso, start - 86400001)).toBe("Upcoming");
  expect(reminder(iso, start - 86400000)).toBe("Within 24 hours");
  expect(reminder(iso, start - 3600000)).toBe("Starts within an hour");
  expect(reminder(iso, start + 1)).toContain("Time passed");
});
