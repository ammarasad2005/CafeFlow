# CafeFlow

One live board that answers a single question for students on campus: **what can I actually get, right now, at Cafe Red or Cafe Blue?**

CafeFlow is the D6 (product-stage) build of Team Dequeue's CS3014 Human-Computer Interaction project. It takes the evaluated D4/D5 prototype to product quality: a responsive, installable PWA backed by a real API and data layer.

## What it does

- **Two stalls, one board** — Cafe Red and Cafe Blue, browsable from the entry screen without walking between cafés.
- **Availability-first menu** — available items stay in their normal menu sections; anything sold out is collected into a single "Currently unavailable" group at the bottom of the board (D6 change C2), so stockouts never break a section's scanning flow.
- **Order card** — tap items to build a card, show it at the counter. The card holds no personal data and lives only in the browser session (sessionStorage), cleared when the card is placed.
- **Always fresh, never stale** — the board API is always dynamic and never cached; there is deliberately no "last updated" freshness stamp in the UI (a locked constraint from the evaluation).
- **Installable & offline-friendly** — web app manifest, service worker and app icons.

## Stack

| Layer | Choice |
| --- | --- |
| Framework | Next.js 16 (App Router), React 19, TypeScript |
| UI | Tailwind CSS 4, shadcn/ui, lucide-react |
| Data | Prisma + SQLite (relational layer), team-authored sample data |
| Product shell | PWA (manifest + service worker) |

The data layer is deliberately relational (Stall → Section → Item) so a stall-verified live feed can replace the sample rows later without touching the UI — the D6 future-work path.

## Mock data

This build runs on the team-authored sample board (items, prices in PKR, availability and ingredients match the D4/D6 sample). The dataset has a single source of truth in [`src/lib/mock-board.ts`](src/lib/mock-board.ts), consumed by:

1. `scripts/seed-board.ts` — writes the rows into SQLite for local development.
2. `/api/board` — served verbatim as a fallback whenever the SQLite file cannot be reached (e.g. ephemeral serverless hosts), so a deployment always shows the same board.

## Getting started

Prerequisites: Node.js 20+ and [bun](https://bun.sh) (or npm/pnpm equivalents).

```bash
bun install          # also generates the Prisma client (postinstall)
bun run db:push      # create the SQLite schema
bun run db:seed      # load the sample board
bun run dev          # http://localhost:3000
```

## Scripts

| Script | Purpose |
| --- | --- |
| `dev` | Development server on port 3000 |
| `build` | Generate Prisma client + production build |
| `start` | Serve the standalone production build |
| `db:push` | Push the Prisma schema to SQLite |
| `db:seed` | Load the sample board into SQLite |
| `lint` | ESLint |

## Deploying

The app deploys to any Node host; on Vercel it builds with the repo defaults. `/api/board` reads the bundled SQLite board file, and falls back to the in-memory sample board if the file is unavailable — no environment variables are required for the demo deployment. Orders never touch the server (the order card lives in the browser session), so the demo is fully functional on serverless infrastructure.

## Course context

- **Course:** CS3014 Human-Computer Interaction, FAST-NUCES Islamabad
- **Team:** D09 — Team Dequeue
- **Deliverable:** D6 — product-stage implementation of the evaluated prototype
- **Design lock-ins carried from D5:** availability split (C2), no freshness stamp, session-only order card, no personal data
