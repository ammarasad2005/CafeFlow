// CafeFlow team-authored sample board — the single source of truth for mock data.
import type { Board, Stall } from "./cafeflow-types";

//
// Used in two places:
//   1. scripts/seed-board.ts — writes these rows into SQLite via Prisma (local dev).
//   2. /api/board fallback   — served verbatim when the SQLite file cannot be
//      reached (e.g. ephemeral serverless hosts), so the live demo always shows
//      the exact same board.
//
// Items, prices, availability and ingredients match the D4 submission's
// data/board.json. verified_at / verified_label are intentionally NOT carried
// over (locked constraint: no freshness stamp in the product UI).

export interface RawItem {
  id: string;
  name: string;
  price: number; // PKR
  available: boolean;
  ingredients: string;
  allergens: string; // comma-separated; kept for data fidelity, not rendered as a filter
  sortOrder: number;
}

export interface RawSection {
  id: string;
  name: string;
  sortOrder: number;
  items: RawItem[];
}

export interface RawStall {
  id: string; // "red" | "blue"
  name: string;
  sections: RawSection[];
}

export const RAW_BOARD: RawStall[] = [
  {
    id: "red",
    name: "Cafe Red",
    sections: [
      {
        id: "red-mains",
        name: "Mains",
        sortOrder: 0,
        items: [
          { id: "R1", name: "Seekh Kebab Roll", price: 250, available: true, ingredients: "flatbread, seekh kebab, onions, chutney", allergens: "gluten", sortOrder: 0 },
          { id: "R2", name: "Chicken Biryani", price: 320, available: true, ingredients: "rice, chicken, biryani masala, yogurt raita", allergens: "milk", sortOrder: 1 },
          { id: "R3", name: "Samosa", price: 80, available: true, ingredients: "pastry, spiced potato, oil", allergens: "gluten", sortOrder: 2 },
          { id: "R4", name: "Chai", price: 70, available: true, ingredients: "tea, milk, sugar", allergens: "milk", sortOrder: 3 },
        ],
      },
      {
        id: "red-desserts",
        name: "Desserts",
        sortOrder: 1,
        items: [
          { id: "R5", name: "Gulab Jamun (2pc)", price: 120, available: false, ingredients: "khoya, syrup", allergens: "milk", sortOrder: 0 },
          { id: "R6", name: "Kulfi", price: 100, available: false, ingredients: "reduced milk, pistachio", allergens: "milk,nuts", sortOrder: 1 },
        ],
      },
    ],
  },
  {
    id: "blue",
    name: "Cafe Blue",
    sections: [
      {
        id: "blue-wok-wraps",
        name: "Wok & Wraps",
        sortOrder: 0,
        items: [
          { id: "B1", name: "Kung Pao Chicken Wrap", price: 400, available: true, ingredients: "tortilla, chicken, kung pao sauce, peanuts", allergens: "peanuts,gluten", sortOrder: 0 },
          { id: "B2", name: "Peanut Noodle Bowl", price: 380, available: true, ingredients: "noodles, peanut sauce, vegetables", allergens: "peanuts,gluten", sortOrder: 1 },
          { id: "B3", name: "Sesame Chicken Rice", price: 350, available: true, ingredients: "rice, chicken, sesame oil, soy", allergens: "soy", sortOrder: 2 },
          { id: "B4", name: "Spring Rolls", price: 220, available: true, ingredients: "vegetables, wrapper, peanut dip", allergens: "peanuts,gluten", sortOrder: 3 },
        ],
      },
      {
        id: "blue-drinks",
        name: "Drinks",
        sortOrder: 1,
        items: [
          { id: "B5", name: "Mango Lassi", price: 150, available: true, ingredients: "yogurt, mango pulp, sugar", allergens: "milk", sortOrder: 0 },
          { id: "B6", name: "Cold Brew", price: 200, available: false, ingredients: "coffee, water, ice", allergens: "", sortOrder: 1 },
        ],
      },
    ],
  },
];

/** The board exactly as /api/board returns it (UI-facing shape: no allergens, no sortOrder). */
export const MOCK_BOARD: Board = {
  stalls: Object.fromEntries(
    RAW_BOARD.map((s): [string, Stall] => [
      s.id,
      {
        id: s.id,
        name: s.name,
        sections: s.sections.map((sec) => ({
          id: sec.id,
          name: sec.name,
          items: sec.items.map((it) => ({
            id: it.id,
            name: it.name,
            price: it.price,
            available: it.available,
            ingredients: it.ingredients,
          })),
        })),
      },
    ])
  ),
};

