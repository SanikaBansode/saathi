export function LoadingBlock({ label }: { label: string }) {
  return (
    <div className="card flex items-center gap-3" role="status" aria-live="polite">
      <span aria-hidden="true" className="h-5 w-5 animate-spin rounded-full border-2 border-calm-300 border-t-calm-700" />
      <span className="font-medium text-calm-800">{label}</span>
    </div>
  );
}

export function ErrorNotice({
  message,
  onRetry,
  retryLabel = 'Try again',
}: {
  message: string;
  onRetry?: () => void;
  retryLabel?: string;
}) {
  return (
    <div
      role="alert"
      className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-900"
    >
      <p>{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="btn-secondary mt-3 min-h-[44px] text-sm">
          {retryLabel}
        </button>
      )}
    </div>
  );
}

export function PageHeading({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="mb-5">
      <h1 className="text-2xl font-bold tracking-tight text-calm-900 sm:text-3xl">{title}</h1>
      {subtitle && <p className="mt-2 max-w-2xl text-base leading-relaxed text-slate-600">{subtitle}</p>}
    </header>
  );
}
