import { describe, it, expect } from "vitest";
import { YARN_WEIGHT_TABLE } from "../lib/gauge-table";

describe("YARN_WEIGHT_TABLE", () => {
  it("contains all 8 CYC weight categories", () => {
    expect(YARN_WEIGHT_TABLE).toHaveLength(8);
  });

  it("has labels from Lace to Jumbo", () => {
    const labels = YARN_WEIGHT_TABLE.map((w) => w.label);
    expect(labels[0]).toContain("Lace");
    expect(labels[labels.length - 1]).toContain("Jumbo");
  });

  it("each category has at least 2 needle sizes", () => {
    for (const weight of YARN_WEIGHT_TABLE) {
      expect(weight.needles.length).toBeGreaterThanOrEqual(2);
    }
  });

  it("needle sizes within a category are sorted ascending", () => {
    for (const weight of YARN_WEIGHT_TABLE) {
      for (let i = 1; i < weight.needles.length; i++) {
        expect(weight.needles[i].mm).toBeGreaterThanOrEqual(weight.needles[i - 1].mm);
      }
    }
  });

  it("larger needles produce fewer stitches (within a category)", () => {
    for (const weight of YARN_WEIGHT_TABLE) {
      for (let i = 1; i < weight.needles.length; i++) {
        expect(weight.needles[i].sts).toBeLessThanOrEqual(weight.needles[i - 1].sts);
      }
    }
  });
});
