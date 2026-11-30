// GET /api/board — today's board for both stalls.
// Primary source: SQLite via Prisma (relational layer, D6 design) — a
// stall-verified feed can replace these rows later without touching the UI.
// Fallback: the team-authored sample board (src/lib/mock-board.ts) is served
// verbatim if the SQLite file cannot be reached (e.g. ephemeral serverless
// hosts), so the deployed demo always shows the full board.
// Freshness is a product promise: always dynamic, never cached.
import { NextResponse } from "next/server";
import { db } from "@/lib/db";
import { MOCK_BOARD } from "@/lib/mock-board";
import type { Board, MenuSection, Stall } from "@/lib/cafeflow-types";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const stalls = await db.stall.findMany({
      orderBy: { id: "asc" },
      include: {
        sections: {
          orderBy: { sortOrder: "asc" },
          include: {
            items: { orderBy: { sortOrder: "asc" } },
          },
        },
      },
    });

    // Empty database (not seeded / trace included an empty file): serve the
    // sample board rather than an unusable empty board. Same contract as the
    // catch below — the demo always shows the full board.
    if (stalls.length === 0) {
      return NextResponse.json(MOCK_BOARD, {
        headers: { "Cache-Control": "no-store" },
      });
    }

    const board: Board = {
      stalls: Object.fromEntries(
        stalls.map((s): [string, Stall] => [
          s.id,
          {
            id: s.id,
            name: s.name,
            sections: s.sections.map(
              (sec): MenuSection => ({
                id: sec.id,
                name: sec.name,
                items: sec.items.map((it) => ({
                  id: it.id,
                  name: it.name,
                  price: it.price,
                  available: it.available,
                  ingredients: it.ingredients,
                })),
              })
            ),
          },
        ])
      ),
    };

    return NextResponse.json(board, {
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    // Deployed-demo fallback: same team-authored data the seed script writes.
    return NextResponse.json(MOCK_BOARD, {
      headers: { "Cache-Control": "no-store" },
    });
  }
}
