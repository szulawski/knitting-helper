const BASE = `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api`;

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface Project {
  id: number;
  project_name: string;
  pattern_name?: string;
  status: string;
  yarn_name?: string;
  orig_yarn?: string;
  orig_gauge_sts?: number;
  orig_gauge_rows?: number;
  orig_cast_on?: number;
  user_yarn_id?: number;
  user_gauge_sts?: number;
  user_gauge_rows?: number;
  target_width_cm?: number;
  target_length_cm?: number;
  calc_cast_on?: number;
  calc_rows?: number;
  generated_instruction?: string;
  original_text?: string;
  required_yarn_g?: number;
  user_needle_mm?: number;
  orig_needle_mm?: number;
  selected_size_index?: number;
  selected_size_label?: string;
  all_heights_cm?: string;
  all_total_lengths_cm?: string;
  garment_type?: string;
  orig_yarn_m_per_100g?: number;
}

export interface Yarn {
  id: number;
  name: string;
  brand?: string;
  weight_category?: string;
  weight_g?: number;
  length_m?: number;
  suggested_needles?: string;
  gauge_stitches?: number;
  gauge_rows?: number;
}

export interface StashEntry {
  id: number;
  yarn_id: number;
  brand?: string;
  yarn_name: string;
  colorway?: string;
  dye_lot?: string;
  skeins: number;
  total_meters?: number;
}

export interface Needle {
  id: number;
  size_mm: number;
  brand?: string;
  cable_type: string;
  cable_length_cm: number;
}

export interface Cable {
  id: number;
  length_cm: number;
  brand?: string;
  compatible_brand?: string;
}

export interface PatternData {
  pattern_name: string;
  suggested_yarn: string;
  garment_type: string;
  gauge_sts: number;
  gauge_rows: number;
  main_needles_mm: number;
  cast_on_sts_smallest: number;
  all_cast_on_sts: string;
  size_labels: string;
  thought_process: string;
  raw_text?: string;
  yarn_grams_all_sizes: string;
  yarn_grams_smallest: number;
  stitch_repeat: number;
  all_heights_cm: string;
  all_total_lengths_cm: string;
}

export interface YarnCheck {
  yarn_name: string;
  weight_g_per_skein: number;
  length_m_per_skein: number;
  total_skeins: number;
  available_g: number;
  available_m: number;
  required_g: number;
  required_g_orig: number;
  required_m: number;
  required_g_user: number;
  sufficient: boolean;
  deficit_g: number;
  deficit_m: number;
  orig_yarn_m_per_100g: number;
  user_m_per_100g: number;
  meter_based: boolean;
  error?: string;
}

// ---------------------------------------------------------------------------
// Projects
// ---------------------------------------------------------------------------

export const api = {
  projects: {
    list: () => req<Project[]>("/projects/"),
    get: (id: number) => req<Project>(`/projects/${id}`),
    create: (data: Partial<Project>) =>
      req<{ id: number }>("/projects/", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: Partial<Project>) =>
      req<Project>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
    saveInstruction: (id: number, instruction: string) =>
      req<{ ok: boolean }>(`/projects/${id}/instruction`, {
        method: "PATCH",
        body: JSON.stringify({ generated_instruction: instruction }),
      }),
    delete: (id: number) => req<void>(`/projects/${id}`, { method: "DELETE" }),
    yarnCheck: (id: number) => req<YarnCheck>(`/projects/${id}/yarn-check`),
  },

  // ---------------------------------------------------------------------------
  // Yarns
  // ---------------------------------------------------------------------------
  yarns: {
    brands: () => req<string[]>("/yarns/brands"),
    list: (brand?: string) =>
      req<Yarn[]>(brand ? `/yarns/?brand=${encodeURIComponent(brand)}` : "/yarns/"),
    create: (data: Partial<Yarn>) =>
      req<{ id: number }>("/yarns/", { method: "POST", body: JSON.stringify(data) }),
  },

  // ---------------------------------------------------------------------------
  // Stash
  // ---------------------------------------------------------------------------
  stash: {
    list: () => req<StashEntry[]>("/stash/"),
    create: (data: { yarn_id: number; colorway?: string; dye_lot?: string; skeins: number }) =>
      req<{ id: number }>("/stash/", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: { colorway?: string; dye_lot?: string; skeins: number }) =>
      req<{ ok: boolean }>(`/stash/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: number) => req<void>(`/stash/${id}`, { method: "DELETE" }),
  },

  // ---------------------------------------------------------------------------
  // Needles
  // ---------------------------------------------------------------------------
  needles: {
    list: () => req<Needle[]>("/needles/"),
    create: (data: Partial<Needle>) =>
      req<{ id: number }>("/needles/", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: Partial<Needle>) =>
      req<{ ok: boolean }>(`/needles/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: number) => req<void>(`/needles/${id}`, { method: "DELETE" }),
  },

  // ---------------------------------------------------------------------------
  // Cables
  // ---------------------------------------------------------------------------
  cables: {
    list: () => req<Cable[]>("/cables/"),
    create: (data: Partial<Cable>) =>
      req<{ id: number }>("/cables/", { method: "POST", body: JSON.stringify(data) }),
    delete: (id: number) => req<void>(`/cables/${id}`, { method: "DELETE" }),
  },

  // ---------------------------------------------------------------------------
  // Calculator
  // ---------------------------------------------------------------------------
  calculator: {
    adapt: (data: {
      orig_stitches: number;
      orig_gauge: number;
      my_gauge: number;
      orig_rows: number;
      orig_row_gauge: number;
      my_row_gauge: number;
      target_width_cm: number;
      target_length_cm: number;
      use_proportional?: boolean;
    }) =>
      req<{ new_stitches: number; new_rows: number; target_width_cm: number; target_length_cm: number }>(
        "/calculator/adapt",
        { method: "POST", body: JSON.stringify(data) }
      ),
  },

  // ---------------------------------------------------------------------------
  // AI
  // ---------------------------------------------------------------------------
  ai: {
    parseText: (text: string) =>
      req<PatternData>("/ai/parse-pattern", { method: "POST", body: JSON.stringify({ text }) }),
    parsePdf: async (file: File) => {
      const form = new FormData();
      form.append("file", file);
      const r = await fetch(`${BASE}/ai/parse-pattern-pdf`, { method: "POST", body: form });
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        const detail = body?.detail ?? `HTTP ${r.status}`;
        throw new Error(detail);
      }
      return r.json() as Promise<PatternData>;
    },
    generateInstruction: (project_id: number, original_text?: string) =>
      req<{ instruction: string }>("/ai/generate-instruction", {
        method: "POST",
        body: JSON.stringify({ project_id, original_text: original_text ?? null }),
      }),
  },
};
