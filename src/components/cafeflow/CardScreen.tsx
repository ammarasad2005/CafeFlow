// S4 My Card — order-card construction and review.
// D6 change C3: payment-adjacent wording replaced with "order total" /
// "order card" / "counter" language, consistent end-to-end.
"use client";

import type { CardLine } from "@/lib/cafeflow-types";
import { money } from "@/lib/cafeflow";

interface CardScreenProps {
  card: CardLine[];
  total: number;
  onRemove: (index: number) => void;
  onDone: () => void;
  onBack: () => void;
}

export function CardScreen({
  card,
  total,
  onRemove,
  onDone,
  onBack,
}: CardScreenProps) {
  return (
    <div>
      <h1>My card</h1>
      {card.length === 0 ? (
        <>
          <div className="cf-empty">
            Your card is empty. Browse the board and tap <em>Add</em> on what
            you want.
          </div>
          <button
            className="cf-btn cf-ghost cf-block"
            style={{ marginTop: 12 }}
            onClick={onBack}
          >
            Back to the board
          </button>
        </>
      ) : (
        <>
          {card.map((it, ix) => (
            <div className="cf-row" key={`${it.id}-${ix}`}>
              <span>{it.name}</span>
              <span style={{ whiteSpace: "nowrap" }}>
                {money(it.price)}{" "}
                <button
                  className="cf-btn cf-ghost cf-remove"
                  onClick={() => onRemove(ix)}
                  aria-label={`remove ${it.name}`}
                >
                  ✕
                </button>
              </span>
            </div>
          ))}
          <div className="cf-row" style={{ fontWeight: 700 }}>
            <span>Order total</span>
            <span>{money(total)}</span>
          </div>
          <button
            className="cf-btn cf-primary cf-block"
            style={{ marginTop: 14 }}
            onClick={onDone}
          >
            Done — order card ready
          </button>
          <button
            className="cf-btn cf-ghost cf-block"
            style={{ marginTop: 8 }}
            onClick={onBack}
          >
            Back to the board
          </button>
        </>
      )}
    </div>
  );
}
