// CafeFlow UI helpers.
import type { MenuSection, MenuItem, Stall } from "@/lib/cafeflow-types";

/** Format PKR the way the evaluated prototype did: "Rs 1,250". */
export function money(n: number): string {
  return "Rs " + n.toLocaleString("en-PK");
}

export const STALL_IDS = ["red", "blue"] as const;

/**
 * D6 change C2: available items stay in their normal menu sections;
 * unavailable items are collected into a single "Currently unavailable"
 * group rendered at the bottom of the board.
 */
export function splitStall(stall: Stall): {
  availableSections: MenuSection[];
  unavailableItems: MenuItem[];
} {
  const availableSections: MenuSection[] = [];
  const unavailableItems: MenuItem[] = [];

  for (const sec of stall.sections) {
    const available = sec.items.filter((it) => it.available);
    if (available.length > 0) {
      availableSections.push({ ...sec, items: available });
    }
    for (const it of sec.items) {
      if (!it.available) unavailableItems.push(it);
    }
  }

  return { availableSections, unavailableItems };
}

export function pluralItems(n: number): string {
  return `${n} item${n === 1 ? "" : "s"}`;
}
