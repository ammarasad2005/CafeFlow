// Registers the CafeFlow service worker (product shell: installable,
// offline-tolerant). Registration failures are silent by design — the app
// works fully online without the SW.
"use client";

import { useEffect } from "react";

export function PwaRegister() {
  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  }, []);
  return null;
}
