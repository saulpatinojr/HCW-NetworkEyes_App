// ──────────────────────────────────────────────────────────────────────────────
// Chart palette constants (Phase F)
// Severity hexes mirror presentation/_lib/metrics.ts SEV_COLORS.
// ──────────────────────────────────────────────────────────────────────────────

export const PALETTE_AQUA = "#2f8d92";
export const PALETTE_AQUA_SOFT = "#90cacd";
export const PALETTE_SAND = "#d79a1e";

/** Grid / axis line color — theme-aware CSS variable defined in globals.css. */
export const CHART_GRID = "var(--chart-grid)";
/** Muted label text color — theme-aware CSS variable defined in globals.css. */
export const CHART_TEXT = "var(--chart-text)";
export const CHART_TEXT_DIM = "var(--chart-text-dim)";

/** Matches SEV_COLORS[*].hex in presentation/_lib/metrics.ts */
export const SEVERITY_HEX: Record<string, string> = {
  CRITICAL: "#ba1a1a",
  HIGH: "#d9807a",
  MEDIUM: "#d79a1e",
  LOW: "#6b79ad",
  INFORMATIONAL: "#8b8e98",
};

export const SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"] as const;

/** Rotating palette for categorical series (categories, regions, …). */
export const CATEGORY_PALETTE = [
  PALETTE_AQUA,
  PALETTE_SAND,
  "#6b79ad",
  "#9a6bab",
  "#d9807a",
  "#4d8a40",
  "#d79a1e",
  "#ba1a1a",
  PALETTE_AQUA_SOFT,
  "#8b8e98",
];

export const TRAFFIC_DIRECTION_HEX: Record<string, string> = {
  east_west: PALETTE_AQUA,
  north_south: PALETTE_SAND,
  management: "#6b79ad",
  unclassified: "#8b8e98",
};

export const TRAFFIC_DIRECTION_LABELS: Record<string, string> = {
  east_west: "East-West",
  north_south: "North-South",
  management: "Management",
  unclassified: "Unclassified",
};
