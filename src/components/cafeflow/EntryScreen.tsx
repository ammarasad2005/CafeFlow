// S1 Entry — no-login landing; doorway-QR target.
// D6 change C3: copy rewritten — no implied filter claim (IA-01), no
// payment-adjacent language (IA-04). Constraint language is consistent
// end-to-end: "order card", "counter".
// D6+ add-on: entry point to the on-device insights & monthly budget
// screen (queue-congestion core unchanged).
interface EntryScreenProps {
  onPeek: () => void;
  onInsights: () => void;
}

export function EntryScreen({ onPeek, onInsights }: EntryScreenProps) {
  return (
    <div>
      <h1>Decide before the counter</h1>
      <p className="cf-muted">
        See today&apos;s board for Cafe Red and Cafe Blue, build your order
        card, and show it at the counter. No login — your card stays on your
        phone only.
      </p>
      <button
        className="cf-btn cf-primary cf-block"
        style={{ marginTop: 14 }}
        onClick={onPeek}
      >
        Peek today&apos;s board
      </button>
      <button
        className="cf-btn cf-ghost cf-block"
        style={{ marginTop: 8 }}
        onClick={onInsights}
        aria-label="Open insights, monthly budget and most-ordered items"
      >
        Insights &amp; monthly budget
      </button>
      <div className="cf-empty" style={{ marginTop: 14 }}>
        On campus? The doorway QR opens this page directly. Install CafeFlow
        from your browser menu (Add to Home Screen) to use it as an app —
        your insights stay on your device.
      </div>
    </div>
  );
}
