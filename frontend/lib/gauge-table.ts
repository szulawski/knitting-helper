/**
 * CYC (Craft Yarn Council) standard gauge reference table.
 * Maps yarn weight category + needle size (mm) → estimated stitches per 10 cm.
 * Values are midpoints of typical ranges — real gauge depends on tension and fibre.
 */

export interface WeightEntry {
  label: string;
  needles: { mm: number; sts: number }[];
}

export const YARN_WEIGHT_TABLE: WeightEntry[] = [
  {
    label: "Lace (0)",
    needles: [
      { mm: 1.5, sts: 40 },
      { mm: 2.0, sts: 37 },
      { mm: 2.25, sts: 34 },
    ],
  },
  {
    label: "Fingering / Sock (1)",
    needles: [
      { mm: 2.25, sts: 32 },
      { mm: 2.5, sts: 30 },
      { mm: 3.0, sts: 28 },
      { mm: 3.25, sts: 27 },
    ],
  },
  {
    label: "Sport / Baby (2)",
    needles: [
      { mm: 3.25, sts: 26 },
      { mm: 3.5, sts: 25 },
      { mm: 3.75, sts: 24 },
    ],
  },
  {
    label: "DK / Light Worsted (3)",
    needles: [
      { mm: 3.75, sts: 24 },
      { mm: 4.0, sts: 23 },
      { mm: 4.5, sts: 21 },
    ],
  },
  {
    label: "Worsted / Aran (4)",
    needles: [
      { mm: 4.5, sts: 20 },
      { mm: 5.0, sts: 18 },
      { mm: 5.5, sts: 16 },
    ],
  },
  {
    label: "Bulky / Chunky (5)",
    needles: [
      { mm: 5.5, sts: 15 },
      { mm: 6.0, sts: 14 },
      { mm: 6.5, sts: 13 },
      { mm: 7.0, sts: 13 },
      { mm: 8.0, sts: 12 },
    ],
  },
  {
    label: "Super Bulky (6)",
    needles: [
      { mm: 8.0, sts: 11 },
      { mm: 9.0, sts: 10 },
      { mm: 10.0, sts: 8 },
      { mm: 12.0, sts: 7 },
      { mm: 12.75, sts: 7 },
    ],
  },
  {
    label: "Jumbo (7)",
    needles: [
      { mm: 12.75, sts: 6 },
      { mm: 15.0, sts: 5 },
      { mm: 20.0, sts: 4 },
    ],
  },
];
