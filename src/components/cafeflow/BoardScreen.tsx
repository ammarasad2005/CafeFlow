// S2 Board — hub screen with stall switcher and menu sections.
// D6 change C2: unavailable items moved out of the main sections into a
// dedicated "Currently unavailable" group at the bottom of the board.
// Available items remain in their normal menu sections.
"use client";

import type { MenuItem, Stall, StallId } from "@/lib/cafeflow-types";
import { money, splitStall } from "@/lib/cafeflow";

interface BoardScreenProps {
  stall: Stall;
  stallId: StallId;
  onSwitchStall: (id: StallId) => void;
  onAdd: (item: MenuItem) => void;
}

function ItemCard({
  item,
  onAdd,
}: {
  item: MenuItem;
  onAdd: (item: MenuItem) => void;
}) {
  return (
    <div className={`cf-item${item.available ? "" : " off"}`}>
      <div className="cf-grow">
        <div className="cf-name">{item.name}</div>
        <div className="cf-ing">{item.ingredients}</div>
      </div>
      <div style={{ textAlign: "right" }}>
        <div className="cf-price">{money(item.price)}</div>
        {item.available ? (
          <button
            className="cf-btn cf-add"
            onClick={() => onAdd(item)}
            aria-label={`Add ${item.name}`}
          >
            Add
          </button>
        ) : (
          <button className="cf-btn cf-add" disabled>
            Out
          </button>
        )}
      </div>
    </div>
  );
}

export function BoardScreen({
  stall,
  stallId,
  onSwitchStall,
  onAdd,
}: BoardScreenProps) {
  const { availableSections, unavailableItems } = splitStall(stall);
  const nothingAvailable = availableSections.length === 0;

  return (
    <div>
      <h1>Today&apos;s board</h1>
      <div className="cf-seg" role="group" aria-label="stall">
        <button
          aria-pressed={stallId === "red"}
          onClick={() => onSwitchStall("red")}
        >
          Cafe Red
        </button>
        <button
          aria-pressed={stallId === "blue"}
          onClick={() => onSwitchStall("blue")}
        >
          Cafe Blue
        </button>
      </div>

      {nothingAvailable ? (
        <div className="cf-empty" style={{ marginTop: 14 }}>
          <strong>Nothing available in this stall right now.</strong>
          <br />
          Try the other stall, or check back after the rush.
          <button
            className="cf-btn cf-primary cf-block"
            style={{ marginTop: 12 }}
            onClick={() => onSwitchStall(stallId === "red" ? "blue" : "red")}
          >
            Switch stall
          </button>
        </div>
      ) : (
        <>
          {availableSections.map((sec) => (
            <div key={sec.id}>
              <div className="cf-section-h">{sec.name}</div>
              {sec.items.map((it) => (
                <ItemCard key={it.id} item={it} onAdd={onAdd} />
              ))}
            </div>
          ))}

          {unavailableItems.length > 0 && (
            <div>
              <div className="cf-section-h unavailable">
                Currently unavailable
              </div>
              {unavailableItems.map((it) => (
                <ItemCard key={it.id} item={it} onAdd={onAdd} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
