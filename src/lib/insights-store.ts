// CafeFlow on-device insights store.
//
// Persists placed-order history and monthly budgets entirely in this
// browser: localStorage holds the data, and a single marker cookie
// (`cafeflow.device`) records that "insights live on this device" so the
// UI can explain the storage state and survive it across visits. Nothing
// is ever sent to the server — the queue-congestion core of CafeFlow is
// untouched; this module only gives students a private log of their own
// café spending (no accounts, no personal data).
//
// Design lock-ins preserved:
// - the live order card itself stays session-only (sessionStorage);
// - an order is logged here only AFTER it is placed ("Board" from the
//   Done screen), matching the README promise "cleared when placed";
// - records hold items + totals only — never names, IDs or contacts.

import type { CardLine, StallId } from "@/lib/cafeflow-types";

/** One aggregated menu item inside a placed order. */
export interface InsightsItem {
  id: string;
  name: string;
  price: number;
  qty: number;
}

/** One placed order, as logged on the device. */
export interface OrderRecord {
  id: string;
  placedAt: string; // ISO timestamp (device-local)
  stallId: StallId;
  stallName: string;
  items: InsightsItem[];
  total: number; // PKR
}

const ORDERS_KEY = "cafeflow.orders.v1";
const BUDGET_KEY = "cafeflow.budget.v1";
const DEVICE_COOKIE = "cafeflow.device";
const COOKIE_MAX_AGE = 60 * 60 * 24 * 365; // 1 year
const MAX_ORDERS = 600;
const MAX_BUDGET_MONTHS = 24;

function ls(): Storage | null {
  try {
    if (typeof window === "undefined") return null;
    return window.localStorage;
  } catch {
    return null;
  }
}

/** Local `YYYY-MM` key for a date (device-local calendar). */
export function monthKey(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

/** The month key for "now" on this device. */
export function currentMonthKey(): string {
  return monthKey(new Date());
}

/* ── device marker cookie ──────────────────────────────────────── */

export function markDevice(): void {
  try {
    document.cookie = `${DEVICE_COOKIE}=1; max-age=${COOKIE_MAX_AGE}; path=/; SameSite=Lax`;
  } catch {
    /* cookies unavailable (private mode) — localStorage still works */
  }
}

export function deviceFlagActive(): boolean {
  try {
    return document.cookie
      .split(";")
      .some((c) => c.trim().startsWith(`${DEVICE_COOKIE}=`));
  } catch {
    return false;
  }
}

function clearDeviceFlag(): void {
  try {
    document.cookie = `${DEVICE_COOKIE}=; max-age=0; path=/; SameSite=Lax`;
  } catch {
    /* ignore */
  }
}

/* ── order history ─────────────────────────────────────────────── */

function isValidRecord(r: unknown): r is OrderRecord {
  if (typeof r !== "object" || r === null) return false;
  const o = r as OrderRecord;
  return (
    typeof o.id === "string" &&
    typeof o.placedAt === "string" &&
    (o.stallId === "red" || o.stallId === "blue") &&
    typeof o.stallName === "string" &&
    Array.isArray(o.items) &&
    typeof o.total === "number"
  );
}

export function loadOrders(): OrderRecord[] {
  const store = ls();
  if (!store) return [];
  try {
    const raw = store.getItem(ORDERS_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isValidRecord);
  } catch {
    return [];
  }
}

function saveOrders(records: OrderRecord[]): void {
  const store = ls();
  if (!store) return;
  try {
    store.setItem(ORDERS_KEY, JSON.stringify(records.slice(0, MAX_ORDERS)));
  } catch {
    /* storage full or blocked — insights silently unavailable */
  }
}

/**
 * Log a placed order (aggregating repeated card lines into quantities).
 * Returns the stored record, or null when the card was empty or storage
 * is unavailable.
 */
export function recordOrder(
  card: CardLine[],
  stallId: StallId,
  stallName: string
): OrderRecord | null {
  const store = ls();
  if (!store || card.length === 0) return null;

  const agg = new Map<string, InsightsItem>();
  for (const line of card) {
    const cur = agg.get(line.id);
    if (cur) cur.qty += 1;
    else {
      agg.set(line.id, {
        id: line.id,
        name: line.name,
        price: line.price,
        qty: 1,
      });
    }
  }
  const items = [...agg.values()];
  const rec: OrderRecord = {
    id: `o_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
    placedAt: new Date().toISOString(),
    stallId,
    stallName,
    items,
    total: items.reduce((s, it) => s + it.price * it.qty, 0),
  };
  saveOrders([rec, ...loadOrders()]);
  markDevice();
  return rec;
}

export function clearInsights(): void {
  const store = ls();
  if (store) {
    try {
      store.removeItem(ORDERS_KEY);
      store.removeItem(BUDGET_KEY);
    } catch {
      /* ignore */
    }
  }
  clearDeviceFlag();
}

/* ── monthly budget ────────────────────────────────────────────── */

function loadBudgetMap(): Record<string, number> {
  const store = ls();
  if (!store) return {};
  try {
    const raw = store.getItem(BUDGET_KEY);
    if (!raw) return {};
    const parsed: unknown = JSON.parse(raw);
    if (typeof parsed !== "object" || parsed === null) return {};
    const out: Record<string, number> = {};
    for (const [k, v] of Object.entries(parsed as Record<string, unknown>)) {
      if (/^\d{4}-\d{2}$/.test(k) && typeof v === "number" && v > 0) {
        out[k] = v;
      }
    }
    return out;
  } catch {
    return {};
  }
}

/** Budget (PKR) set for `month` ("YYYY-MM"), or null when unset. */
export function getBudget(month: string): number | null {
  const v = loadBudgetMap()[month];
  return typeof v === "number" && v > 0 ? v : null;
}

export function setBudget(month: string, amount: number): void {
  const store = ls();
  if (!store || !/^\d{4}-\d{2}$/.test(month)) return;
  const map = loadBudgetMap();
  if (amount > 0) map[month] = Math.round(amount);
  else delete map[month];
  // keep only the most recent MAX_BUDGET_MONTHS entries
  const keys = Object.keys(map).sort();
  while (keys.length > MAX_BUDGET_MONTHS) delete map[keys.shift() as string];
  try {
    store.setItem(BUDGET_KEY, JSON.stringify(map));
  } catch {
    /* ignore */
  }
  markDevice();
}
