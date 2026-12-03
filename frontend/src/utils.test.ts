import { describe, expect, it } from "vitest";
import { formatScore, riskColor, scoreColor, scoreLabel } from "./utils";

describe("score helpers", () => {
  it("labels scores correctly", () => {
    expect(scoreLabel(95)).toBe("Excellent");
    expect(scoreLabel(80)).toBe("Good");
    expect(scoreLabel(60)).toBe("Fair");
    expect(scoreLabel(20)).toBe("Needs work");
    expect(scoreLabel(null)).toBe("—");
  });

  it("formats scores to one decimal", () => {
    expect(formatScore(83.456)).toBe("83.5");
    expect(formatScore(null)).toBe("—");
  });

  it("colours scores from green to red", () => {
    expect(scoreColor(95)).toBe("#22c55e");
    expect(scoreColor(10)).toBe("#ef4444");
  });

  it("colours risk levels", () => {
    expect(riskColor("critical")).toBe("#dc2626");
    expect(riskColor("low")).toBe("#22c55e");
  });
});
