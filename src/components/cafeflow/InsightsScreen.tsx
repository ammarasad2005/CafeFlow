// S6 Insights — monthly budget tracking, daily expenses and item
// frequency, computed entirely from the on-device order log
// (localStorage + one marker cookie; see src/lib/insights-store.ts).
//
// The queue-congestion core of CafeFlow is untouched: this screen is an
// add-on that helps students plan café spending from their seat — decide
// the whole day's (or week's) order before walking to the counter.
"use client";

import { useEffect, useMemo, useState } from "react";
import type { OrderRecord } from "@/lib/insights-store";
import {
  clearInsights,
  currentMonthKey,
  deviceFlagActive,
  getBudget,
  loadOrders,
  monthKey,
  setBudget,
} from "@/lib/insights-store";
import { money } from "@/lib/cafeflow";

interface ItemFreq {
  name: string;
  qty: number;
  spend: number;
}

const MONTHS_BACK_LIMIT = 12;

function parseMonth(key: string): { year: number; idx: number } {
  const [y, m] = key.split("-").map(Number);
  return { year: y, idx: m - 1 };
}

function monthLabel(key: string): string {
  const { year, idx } = parseMonth(key);
  return new Date(year, idx, 1).toLocaleDateString("en-PK", {
    month: "long",
    year: "numeric",
  });
}

export function InsightsScreen() {
  const [ready, setReady] = useState(false);
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [month, setMonth] = useState("");
  const [budgetVal, setBudgetVal] = useState<number | null>(null);
  const [budgetInput, setBudgetInput] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);
  const [onDevice, setOnDevice] = useState(false);

  // Insights data exists only in this browser — load after mount.
  useEffect(() => {
    const now = currentMonthKey();
    setMonth(now);
    setOrders(loadOrders());
    setBudgetVal(getBudget(now));
    setBudgetInput("");
    setOnDevice(deviceFlagActive());
    setReady(true);
  }, []);

  const shiftMonth = (delta: number) => {
    if (!month) return;
    const { year, idx } = parseMonth(month);
    const next = monthKey(new Date(year, idx + delta, 1));
    setMonth(next);
    setBudgetVal(getBudget(next));
    setBudgetInput("");
    setConfirmClear(false);
  };

  const stats = useMemo(() => {
    if (!month) return null;
    const { year, idx } = parseMonth(month);
    const daysInMonth = new Date(year, idx + 1, 0).getDate();
    const isCurrent = month === currentMonthKey();
    const dayNow = isCurrent ? new Date().getDate() : daysInMonth;
    const monthOrders = orders.filter(
      (o) => o.placedAt.slice(0, 7) === month
    );

    const perDay = new Array<number>(daysInMonth).fill(0);
    let spend = 0;
    const freq = new Map<string, ItemFreq>();
    const stalls = { red: 0, blue: 0 };
    for (const o of monthOrders) {
      spend += o.total;
      const day = new Date(o.placedAt).getDate();
      if (day >= 1 && day <= daysInMonth) perDay[day - 1] += o.total;
      stalls[o.stallId] += 1;
      for (const it of o.items) {
        const cur = freq.get(it.name);
        if (cur) {
          cur.qty += it.qty;
          cur.spend += it.price * it.qty;
        } else {
          freq.set(it.name, { name: it.name, qty: it.qty, spend: it.price * it.qty });
        }
      }
    }
    const topItems = [...freq.values()]
      .sort((a, b) => b.qty - a.qty || b.spend - a.spend)
      .slice(0, 5);
    const busiestDay = perDay.reduce(
      (best, v, i) => (v > perDay[best] ? i : best),
      0
    );
    return {
      monthOrders,
      spend,
      perDay,
      daysInMonth,
      dayNow,
      isCurrent,
      topItems,
      stalls,
      busiestDayIndex: busiestDay,
      avgPerDay: dayNow > 0 ? spend / dayNow : 0,
      projection:
        dayNow >= 3 && spend > 0 ? (spend / dayNow) * daysInMonth : null,
    };
  }, [orders, month]);

  const saveBudget = () => {
    const v = Number.parseFloat(budgetInput.replace(/[^\d.]/g, ""));
    if (!Number.isFinite(v) || v <= 0) return;
    setBudget(month, v);
    setBudgetVal(Math.round(v));
  };

  const doClear = () => {
    clearInsights();
    setOrders([]);
    setBudgetVal(null);
    setBudgetInput("");
    setConfirmClear(false);
    setOnDevice(false);
  };

  const canGoBack = useMemo(() => {
    if (!month) return false;
    const limit = new Date();
    limit.setMonth(limit.getMonth() - MONTHS_BACK_LIMIT);
    return month > monthKey(limit);
  }, [month]);

  if (!ready || !month || !stats) {
    return (
      <div>
        <h1>Your insights</h1>
        <div className="cf-skel" style={{ marginTop: 12 }} />
        <div className="cf-skel" style={{ marginTop: 8 }} />
      </div>
    );
  }

  const { monthOrders, spend, perDay, daysInMonth, dayNow, isCurrent, topItems, stalls } = stats;
  const totalOrders = monthOrders.length;
  const daysLeft = Math.max(0, daysInMonth - dayNow);
  const budget = budgetVal;
  const budgetPct = budget ? Math.min(100, Math.round((spend / budget) * 100)) : 0;
  const overBy = budget ? spend - budget : 0;
  const budgetTone = !budget ? "ok" : budgetPct > 100 ? "err" : budgetPct > 75 ? "warn" : "ok";
  const maxDay = Math.max(...perDay, 1);
  const busiestDaySpend = perDay[stats.busiestDayIndex];
  const stallTotal = stalls.red + stalls.blue;

  return (
    <div>
      <h1>Your insights</h1>
      <p className="cf-muted">
        A private log of your placed orders — monthly spend, daily expenses
        and what you order most. Everything stays in this browser; no
        account and nothing is sent to the café.
      </p>

      {/* month navigation */}
      <div className="cf-ins-monthnav" style={{ margin: "4px 0 2px" }}>
        <button
          className="cf-btn cf-ghost"
          onClick={() => shiftMonth(-1)}
          disabled={!canGoBack}
          aria-label="Previous month"
        >
          ‹
        </button>
        <strong style={{ color: "var(--cf-navy)" }}>{monthLabel(month)}</strong>
        <button
          className="cf-btn cf-ghost"
          onClick={() => shiftMonth(1)}
          disabled={isCurrent}
          aria-label="Next month"
        >
          ›
        </button>
      </div>

      {orders.length === 0 && (
        <div className="cf-empty" style={{ marginTop: 10 }}>
          Your insights will appear here after you place your first order
          card at the counter. Set a monthly budget below and CafeFlow will
          keep track for you — on this device only.
        </div>
      )}

      {/* stat cards */}
      <div className="cf-ins-grid" style={{ marginTop: 12 }}>
        <div className="cf-ins-card">
          <div className="cf-ins-num">{money(spend)}</div>
          <div className="cf-ins-label">spent this month</div>
        </div>
        <div className="cf-ins-card">
          <div className="cf-ins-num">{totalOrders}</div>
          <div className="cf-ins-label">
            {totalOrders === 1 ? "order placed" : "orders placed"}
          </div>
        </div>
      </div>

      {/* budget */}
      <div className="cf-ins-card" style={{ marginTop: 10 }}>
        <h2>Monthly budget</h2>
        {budget ? (
          <>
            <div
              className="cf-ins-track"
              role="img"
              aria-label={`${budgetPct} percent of the monthly budget used`}
            >
              <div className={`cf-ins-fill ${budgetTone}`} style={{ width: `${Math.max(budgetPct, 2)}%` }} />
            </div>
            <div className="cf-row" style={{ borderTop: "none", marginTop: 6 }}>
              <span className="cf-muted">
                {money(spend)} of {money(budget)} ({budgetPct}%)
              </span>
              <strong style={{ color: budgetTone === "err" ? "var(--cf-err)" : "var(--cf-navy)" }}>
                {overBy > 0 ? `${money(overBy)} over` : `${money(budget - spend)} left`}
              </strong>
            </div>
            {overBy <= 0 && daysLeft > 0 && (
              <p className="cf-muted" style={{ margin: "2px 0 0" }}>
                About {money(Math.ceil((budget - spend) / daysLeft))} a day for
                the remaining {daysLeft} {daysLeft === 1 ? "day" : "days"}.
              </p>
            )}
            {stats.projection !== null && (
              <p className="cf-muted" style={{ margin: "2px 0 0" }}>
                At this pace: about {money(Math.round(stats.projection))} by
                month end.
              </p>
            )}
          </>
        ) : (
          <>
            <p className="cf-muted" style={{ margin: "0 0 8px" }}>
              Set a monthly budget and CafeFlow tracks your spend against it.
            </p>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                className="cf-input"
                inputMode="numeric"
                placeholder="e.g. 6000"
                value={budgetInput}
                onChange={(e) => setBudgetInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") saveBudget();
                }}
                aria-label="Monthly budget in rupees"
              />
              <button
                className="cf-btn cf-primary"
                style={{ whiteSpace: "nowrap" }}
                onClick={saveBudget}
              >
                Set budget
              </button>
            </div>
          </>
        )}
      </div>

      {/* daily expenses */}
      {totalOrders > 0 && (
        <div className="cf-ins-card" style={{ marginTop: 10 }}>
          <h2>Daily expenses</h2>
          <div
            className="cf-ins-cols"
            role="img"
            aria-label={`Daily spending across ${monthLabel(month)}; busiest day spent ${money(busiestDaySpend)}`}
          >
            {perDay.map((v, i) => (
              <div
                key={i}
                className={`cf-ins-col${i === dayNow - 1 && isCurrent ? " today" : ""}${v === 0 ? " zero" : ""}`}
                style={{ height: v === 0 ? 2 : `${Math.max(8, Math.round((v / maxDay) * 100))}%` }}
                title={`Day ${i + 1}: ${money(v)}`}
              />
            ))}
          </div>
          <div className="cf-ins-days" aria-hidden="true">
            {perDay.map((_, i) => (
              <span key={i}>{(i + 1) % 5 === 0 || i === 0 ? i + 1 : ""}</span>
            ))}
          </div>
          {busiestDaySpend > 0 && (
            <p className="cf-muted" style={{ margin: "8px 0 0" }}>
              Biggest day: {stats.busiestDayIndex + 1} {monthLabel(month).split(" ")[0]} ·{" "}
              {money(busiestDaySpend)}. Average {money(Math.round(stats.avgPerDay))} a day so far.
            </p>
          )}
        </div>
      )}

      {/* most ordered items */}
      {topItems.length > 0 && (
        <div className="cf-ins-card" style={{ marginTop: 10 }}>
          <h2>Most ordered items</h2>
          {topItems.map((it) => {
            const maxQty = topItems[0].qty;
            return (
              <div key={it.name} style={{ margin: "8px 0" }}>
                <div className="cf-row" style={{ borderTop: "none", padding: "2px 0" }}>
                  <span>{it.name}</span>
                  <span className="cf-muted">
                    ×{it.qty} · {money(it.spend)}
                  </span>
                </div>
                <div className="cf-ins-hbarwrap">
                  <div
                    className="cf-ins-hbar"
                    style={{ width: `${Math.max(6, Math.round((it.qty / maxQty) * 100))}%` }}
                  />
                </div>
              </div>
            );
          })}
          {stallTotal > 0 && (
            <p className="cf-muted" style={{ margin: "10px 0 0" }}>
              Your stalls:{" "}
              <span className="cf-tag">Cafe Red · {stalls.red}</span>{" "}
              <span className="cf-tag">Cafe Blue · {stalls.blue}</span>
            </p>
          )}
        </div>
      )}

      {/* recent orders */}
      {monthOrders.length > 0 && (
        <div className="cf-ins-card" style={{ marginTop: 10 }}>
          <h2>Recent orders</h2>
          {monthOrders.slice(0, 5).map((o) => {
            const d = new Date(o.placedAt);
            return (
              <div className="cf-row" key={o.id}>
                <span>
                  <strong>
                    {d.toLocaleDateString("en-PK", { day: "numeric", month: "short" })}
                  </strong>{" "}
                  <span className="cf-muted">
                    {d.toLocaleTimeString("en-PK", {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}{" "}
                    · {o.stallName}
                  </span>
                  <div className="cf-muted">
                    {o.items.map((it) => `${it.name}${it.qty > 1 ? ` ×${it.qty}` : ""}`).join(", ")}
                  </div>
                </span>
                <strong style={{ color: "var(--cf-navy)", whiteSpace: "nowrap" }}>
                  {money(o.total)}
                </strong>
              </div>
            );
          })}
        </div>
      )}

      {/* data control */}
      <div className="cf-ins-card" style={{ marginTop: 10 }}>
        <h2>Your data</h2>
        <p className="cf-muted" style={{ margin: "0 0 8px" }}>
          {onDevice
            ? "Marked on this device: history and budget live in this browser (localStorage), with one cookie (cafeflow.device) that simply records that they exist here. Nothing ever reaches the café's servers."
            : "Insights use this browser's local storage, plus one cookie (cafeflow.device) that marks that data lives on this device. Nothing ever reaches the café's servers."}
        </p>
        {orders.length > 0 && (
          <button
            className={`cf-btn cf-block ${confirmClear ? "cf-danger" : "cf-ghost"}`}
            onClick={() => (confirmClear ? doClear() : setConfirmClear(true))}
          >
            {confirmClear
              ? "Tap again to erase everything on this device"
              : "Clear on-device history and budget"}
          </button>
        )}
      </div>

    </div>
  );
}
