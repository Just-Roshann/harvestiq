import { describe, expect, it } from "vitest";
import { formatINR, formatSignedINR, strategyShortLabel } from "../utils";

describe("HARVESTIQ formatting utilities", () => {
  it("formats INR values accurately", () => {
    expect(formatINR(250000)).toBe("₹2,50,000");
    expect(formatINR(0)).toBe("₹0");
    expect(formatINR(null)).toBe("—");
  });

  it("formats compact INR labels", () => {
    expect(formatINR(258000, true)).toBe("₹2.58 L");
    expect(formatINR(16500, true)).toBe("₹16.5K");
  });

  it("formats signed INR deltas", () => {
    expect(formatSignedINR(12400)).toBe("+₹12,400");
    expect(formatSignedINR(-4500)).toBe("-₹4,500");
  });

  it("maps strategy keys to human labels", () => {
    expect(strategyShortLabel("sell_now")).toBe("Sell Now");
    expect(strategyShortLabel("store_later")).toBe("Store & Sell Later");
    expect(strategyShortLabel("transport_alt")).toBe("Transport to Alt Mandi");
  });
});
