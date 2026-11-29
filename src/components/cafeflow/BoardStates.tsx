// Loading skeletons + load-error recovery path (S0).
// Language kept constraint-compliant: errors point users to the counter.
interface BoardLoadingProps {
  count?: number;
}

export function BoardLoading({ count = 4 }: BoardLoadingProps) {
  return (
    <div>
      <h1 style={{ fontSize: "1rem" }}>Loading today&apos;s board…</h1>
      {Array.from({ length: count }, (_, i) => (
        <span className="cf-skel" key={i} aria-hidden="true" />
      ))}
    </div>
  );
}

interface BoardErrorProps {
  onRetry: () => void;
}

export function BoardError({ onRetry }: BoardErrorProps) {
  return (
    <div>
      <div className="cf-banner err" role="alert">
        <strong>Today&apos;s board didn&apos;t load.</strong>
        <br />
        Check your connection and tap <em>Retry</em> — or confirm today&apos;s
        items at the stall counter.
      </div>
      <button className="cf-btn cf-primary cf-block" onClick={onRetry}>
        Retry
      </button>
    </div>
  );
}
