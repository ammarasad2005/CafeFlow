// Persistent order-card bar (D6 change C1).
// - clear persistent label: "Your order card · N items"
// - strengthened visual weight: navy top border + soft shadow
// - subtle entrance animation on first appearance (CSS respects
//   prefers-reduced-motion)
"use client";

import { money, pluralItems } from "@/lib/cafeflow";

interface OrderCardBarProps {
  count: number;
  total: number;
  entering: boolean;
  onOpen: () => void;
}

export function OrderCardBar({
  count,
  total,
  entering,
  onOpen,
}: OrderCardBarProps) {
  return (
    <div
      className={`cf-cardbar${entering ? " cf-cb-enter" : ""}`}
      aria-label={`Your order card, ${pluralItems(count)}, ${money(total)}`}
    >
      <div>
        <div className="cf-cb-total">{money(total)}</div>
        <div className="cf-cb-label">Your order card · {pluralItems(count)}</div>
      </div>
      <button
        className="cf-btn cf-primary"
        style={{ marginLeft: "auto" }}
        onClick={onOpen}
      >
        My card
      </button>
    </div>
  );
}
