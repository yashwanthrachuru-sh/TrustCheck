/** Skeleton placeholders used while real data loads. */

export function SkeletonLine({ width = "100%" }) {
  return <span className="skeleton skeleton-line" style={{ width }} aria-hidden="true" />;
}

export function SkeletonCard({ lines = 3 }) {
  return (
    <div className="card skeleton-card" aria-hidden="true">
      <SkeletonLine width="35%" />
      {Array.from({ length: lines }).map((_, index) => (
        <SkeletonLine key={index} width={`${85 - index * 8}%`} />
      ))}
    </div>
  );
}

export function SkeletonPage({ cards = 3, label = "Loading…" }) {
  return (
    <div className="page" aria-busy="true">
      <span className="sr-only" role="status">
        {label}
      </span>
      <div className="skeleton-head">
        <SkeletonLine width="120px" />
        <SkeletonLine width="min(340px, 70vw)" />
        <SkeletonLine width="min(460px, 85vw)" />
      </div>
      <div className="stat-grid">
        {Array.from({ length: 4 }).map((_, index) => (
          <div className="stat skeleton-stat" key={index} aria-hidden="true">
            <SkeletonLine width="34px" />
            <SkeletonLine width="55px" />
            <SkeletonLine width="70%" />
          </div>
        ))}
      </div>
      {Array.from({ length: cards }).map((_, index) => (
        <SkeletonCard key={index} lines={index === 0 ? 4 : 3} />
      ))}
    </div>
  );
}
