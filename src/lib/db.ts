import path from "path"
import { PrismaClient } from '@prisma/client'

// DATABASE_URL is set in local dev (.env). On hosts where it is absent, resolve
// the seeded SQLite file relative to the app root so the board API keeps working
// in deployed environments (the file is traced into the bundle via
// outputFileTracingIncludes in next.config.ts). If the file is still unreachable,
// /api/board falls back to the in-memory sample board (src/lib/mock-board.ts).
const dbUrl =
  process.env.DATABASE_URL ?? `file:${path.join(process.cwd(), "db", "custom.db")}`

const globalForPrisma = globalThis as unknown as {
  prisma: PrismaClient | undefined
}

export const db =
  globalForPrisma.prisma ??
  new PrismaClient({
    log: process.env.NODE_ENV === "production" ? ["error"] : ["query"],
    datasourceUrl: dbUrl,
  })

if (process.env.NODE_ENV !== 'production') globalForPrisma.prisma = db
