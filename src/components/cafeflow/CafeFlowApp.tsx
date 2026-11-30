// CafeFlow — Order Card for the campus café ("decide before the counter").
// Product build assembled from the D4 interactive prototype (kept as the
// base) with the D6 iteration applied: C1 order-card bar, C2 currently-
// unavailable section, C3 constraint-compliant language. C4 (wait/queue
// signal) is deliberately NOT implemented — R5 scoped out.
//
// The order card lives only in the browser session (sessionStorage, cleared
// when the tab closes) — no accounts, no identifiers, per the responsible-
// design analysis in D6 Part A.
//
// D6+ add-on (unchanged core): once an order is PLACED at the counter
// ("Board"/"Insights" from the Done screen), it is logged to a private
// on-device insights store (localStorage + one marker cookie) that powers
// monthly budget tracking, daily expenses and item frequency. The live
// card itself remains session-only; nothing leaves the device.
"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { Board, CardLine, MenuItem, StallId } from "@/lib/cafeflow-types";
import { money, STALL_IDS } from "@/lib/cafeflow";
import { EntryScreen } from "./EntryScreen";
import { BoardScreen } from "./BoardScreen";
import { CardScreen } from "./CardScreen";
import { DoneScreen } from "./DoneScreen";
import { OrderCardBar } from "./OrderCardBar";
import { BoardError, BoardLoading } from "./BoardStates";
import { InsightsScreen } from "./InsightsScreen";
import { PwaRegister } from "./PwaRegister";
import { recordOrder } from "@/lib/insights-store";

type Route = "entry" | "board" | "card" | "done" | "insights";
type LoadState = "loading" | "ready" | "error";

const CARD_KEY = "cafeflow.card.v1";
const STALL_KEY = "cafeflow.stall.v1";
const TOAST_MS = 2400;

function isStallId(v: string | null): v is StallId {
  return v === "red" || v === "blue";
}

function readSessionCard(): CardLine[] {
  try {
    const raw = sessionStorage.getItem(CARD_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (it): it is CardLine =>
        typeof it === "object" &&
        it !== null &&
        typeof (it as CardLine).id === "string" &&
        typeof (it as CardLine).name === "string" &&
        typeof (it as CardLine).price === "number"
    );
  } catch {
    return [];
  }
}

export function CafeFlowApp() {
  const [loadState, setLoadState] = useState<LoadState>("loading");
  const [board, setBoard] = useState<Board | null>(null);
  const [stallId, setStallId] = useState<StallId>("red");
  const [card, setCard] = useState<CardLine[]>([]);
  const [route, setRoute] = useState<Route>("entry");
  const [toast, setToast] = useState("");
  const [toastVisible, setToastVisible] = useState(false);
  const [barEntering, setBarEntering] = useState(false);

  const mainRef = useRef<HTMLElement>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const enterTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const restored = useRef(false);
  const returnRoute = useRef<Route>("entry");

  const total = useMemo(
    () => card.reduce((sum, it) => sum + it.price, 0),
    [card]
  );

  // ── Board loading (network-first; freshness is a product promise) ──
  const loadBoard = useCallback(async () => {
    setLoadState("loading");
    try {
      const res = await fetch("/api/board", { cache: "no-store" });
      if (!res.ok) throw new Error("board load failed");
      const data = (await res.json()) as Board;
      if (!data?.stalls?.red || !data?.stalls?.blue) {
        throw new Error("board malformed");
      }
      setBoard(data);
      setLoadState("ready");
    } catch {
      setLoadState("error");
    }
  }, []);

  // Restore session-scoped card + stall choice, then load the board.
  useEffect(() => {
    restored.current = true;
    setCard(readSessionCard());
    const savedStall = sessionStorage.getItem(STALL_KEY);
    if (isStallId(savedStall)) setStallId(savedStall);
    void loadBoard();
    return () => {
      if (toastTimer.current) clearTimeout(toastTimer.current);
      if (enterTimer.current) clearTimeout(enterTimer.current);
    };
  }, [loadBoard]);

  // Persist the card for this browser session only.
  useEffect(() => {
    if (!restored.current) return;
    sessionStorage.setItem(CARD_KEY, JSON.stringify(card));
  }, [card]);

  // Persist stall choice for this browser session only.
  useEffect(() => {
    if (!restored.current) return;
    sessionStorage.setItem(STALL_KEY, stallId);
  }, [stallId]);

  // Route change → move focus to main content (prototype keyboard behaviour).
  const go = useCallback((r: Route) => {
    setRoute(r);
    requestAnimationFrame(() => mainRef.current?.focus());
  }, []);

  const openInsights = useCallback(() => {
    if (route === "insights") {
      go(returnRoute.current);
    } else {
      returnRoute.current = route === "done" ? "board" : route;
      go("insights");
    }
  }, [route, go]);

  const speak = useCallback((msg: string) => {
    setToast(msg);
    setToastVisible(true);
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToastVisible(false), TOAST_MS);
  }, []);

  const addToCard = useCallback(
    (item: MenuItem) => {
      setCard((prev) => {
        const next = [
          ...prev,
          { id: item.id, name: item.name, price: item.price },
        ];
        const nextTotal = next.reduce((s, it) => s + it.price, 0);
        speak(`Added ${item.name} — order total ${money(nextTotal)}`);
        if (prev.length === 0) {
          // C1: subtle entrance on first appearance.
          setBarEntering(true);
          if (enterTimer.current) clearTimeout(enterTimer.current);
          enterTimer.current = setTimeout(() => setBarEntering(false), 300);
        }
        return next;
      });
    },
    [speak]
  );

  const removeFromCard = useCallback(
    (ix: number) => {
      setCard((prev) => {
        const removed = prev[ix];
        if (!removed) return prev;
        const next = prev.filter((_, i) => i !== ix);
        const nextTotal = next.reduce((s, it) => s + it.price, 0);
        speak(`Removed ${removed.name} — order total ${money(nextTotal)}`);
        return next;
      });
    },
    [speak]
  );

  const stall = board?.stalls[stallId] ?? null;

  /**
   * The order is placed at the counter: log it to the on-device insights
   * store, clear the session card ("cleared when placed") and move on.
   */
  const finishAtCounter = useCallback(
    (target: Route) => {
      if (card.length > 0) {
        const stallName = stall?.name ?? (stallId === "red" ? "Cafe Red" : "Cafe Blue");
        const rec = recordOrder(card, stallId, stallName);
        if (rec) {
          setCard([]);
          speak(`Order logged to your on-device insights — ${money(rec.total)}`);
        }
      }
      go(target);
    },
    [card, stall, stallId, speak, go]
  );

  return (
    <div className="cf-root">
      <PwaRegister />
      <a className="cf-skip" href="#cf-main">
        Skip to content
      </a>

      <div className="cf-app">
        <header className="cf-header">
          <div className="cf-brand">
            Cafe<span>Flow</span>
          </div>
          <div className="cf-sub">campus café companion</div>
          <button
            className="cf-navbtn"
            onClick={openInsights}
            aria-label={
              route === "insights"
                ? "Close insights and go back"
                : "Open insights, budget and item frequency"
            }
          >
            {route === "insights" ? "Close" : "Insights"}
          </button>
        </header>

        <main id="cf-main" className="cf-main" tabIndex={-1} ref={mainRef}>
          <div className="cf-view">
            {loadState === "loading" && <BoardLoading />}
            {loadState === "error" && <BoardError onRetry={() => void loadBoard()} />}
            {loadState === "ready" && route === "entry" && (
              <EntryScreen onPeek={() => go("board")} onInsights={openInsights} />
            )}
            {loadState === "ready" && route === "board" && stall && (
              <BoardScreen
                stall={stall}
                stallId={stallId}
                onSwitchStall={setStallId}
                onAdd={addToCard}
              />
            )}
            {loadState === "ready" && route === "card" && (
              <CardScreen
                card={card}
                total={total}
                onRemove={removeFromCard}
                onDone={() => go("done")}
                onBack={() => go("board")}
              />
            )}
            {loadState === "ready" && route === "done" && (
              <DoneScreen
                total={total}
                onBoard={() => finishAtCounter("board")}
                onInsights={() => finishAtCounter("insights")}
                onEditCard={() => go("card")}
              />
            )}
            {loadState === "ready" && route === "insights" && <InsightsScreen />}
          </div>
        </main>

        {card.length > 0 && (
          <OrderCardBar
            count={card.length}
            total={total}
            entering={barEntering}
            onOpen={() => go("card")}
          />
        )}

        <div
          className={`cf-toast${toastVisible ? " show" : ""}`}
          role="status"
          aria-live="polite"
        >
          {toast}
        </div>

        <footer className="cf-footer">
          Team Dequeue · D09 — sample board data, team-authored. Confirm items
          and prices at the counter.
        </footer>
      </div>
    </div>
  );
}
