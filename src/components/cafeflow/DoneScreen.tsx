// S5 Done — order-ready state.
// D6 change C3: "Card ready" heading and residual payment phrasing replaced
// with "Show this list at the counter" / "order total" / "order card".
// C4: no wait/queue/busy signal anywhere — R5 explicitly scoped out.
// D6+ add-on: after the counter, tapping Board or Insights logs the order
// to the private on-device insights store and clears the placed card.
"use client";

import { money } from "@/lib/cafeflow";

interface DoneScreenProps {
  total: number;
  onBoard: () => void;
  onInsights: () => void;
  onEditCard: () => void;
}

export function DoneScreen({
  total,
  onBoard,
  onInsights,
  onEditCard,
}: DoneScreenProps) {
  return (
    <div className="cf-bigdone">
      <div className="cf-mark" aria-hidden="true">
        ✔
      </div>
      <h1 style={{ margin: "8px 0 4px" }}>Show this list at the counter</h1>
      <p className="cf-muted">
        At the counter, read the items from your order card — the staff will
        confirm your order total.
      </p>
      <div className="cf-amt">{money(total)}</div>
      <div className="cf-muted" style={{ marginTop: 6 }}>
        as listed on your order card
      </div>
      <button
        className="cf-btn cf-primary cf-block"
        style={{ marginTop: 16 }}
        onClick={onBoard}
      >
        Board
      </button>
      <button
        className="cf-btn cf-ghost cf-block"
        style={{ marginTop: 8 }}
        onClick={onInsights}
      >
        Insights &amp; budget
      </button>
      <button
        className="cf-btn cf-ghost cf-block"
        style={{ marginTop: 8 }}
        onClick={onEditCard}
      >
        Edit card
      </button>
      <p className="cf-muted" style={{ marginTop: 10, marginBottom: 0 }}>
        After the counter, tap <strong>Board</strong> — the order is then
        logged to Insights on this device only, and the card clears.
      </p>
    </div>
  );
}
