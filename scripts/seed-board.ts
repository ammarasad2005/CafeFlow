// Seed the CafeFlow board with the team-authored sample data (D4/D6 sample board).
// The rows live in src/lib/mock-board.ts — the single source of truth shared
// with the /api/board deployment fallback, so SQLite and the fallback always
// serve identical data.
import { PrismaClient } from "@prisma/client";
import { RAW_BOARD } from "../src/lib/mock-board";

const db = new PrismaClient();

async function main() {
  await db.item.deleteMany();
  await db.section.deleteMany();
  await db.stall.deleteMany();

  for (const stall of RAW_BOARD) {
    await db.stall.create({
      data: {
        id: stall.id,
        name: stall.name,
        sections: {
          create: stall.sections.map((sec) => ({
            id: sec.id,
            name: sec.name,
            sortOrder: sec.sortOrder,
            items: { create: sec.items },
          })),
        },
      },
    });
  }

  const counts = await db.$transaction([
    db.stall.count(),
    db.section.count(),
    db.item.count(),
  ]);
  console.log(`Seeded: ${counts[0]} stalls, ${counts[1]} sections, ${counts[2]} items.`);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(() => db.$disconnect());
