// CafeFlow shared types — board data contract between /api/board and the UI.

export interface MenuItem {
  id: string;
  name: string;
  price: number;
  available: boolean;
  ingredients: string;
}

export interface MenuSection {
  id: string;
  name: string;
  items: MenuItem[];
}

export interface Stall {
  id: string;
  name: string;
  sections: MenuSection[];
}

export interface Board {
  stalls: Record<string, Stall>;
}

/** One line on the order card. Kept minimal by design: the card never holds
 *  personal data and lives only in the browser session. */
export interface CardLine {
  id: string;
  name: string;
  price: number;
}

export type StallId = "red" | "blue";
