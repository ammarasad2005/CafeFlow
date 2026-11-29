// S1 Entry — no-login landing; doorway-QR target.
// D6 change C3: copy rewritten — no implied filter claim (IA-01), no
// payment-adjacent language (IA-04). Constraint language is consistent
// end-to-end: "order card", "counter".
interface EntryScreenProps {
  onPeek: () => void;
}

export function EntryScreen({ onPeek }: EntryScreenProps) {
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
      <div className="cf-empty" style={{ marginTop: 14 }}>
        On campus? The doorway QR opens this page directly.
      </div>
    </div>
  );
}
