interface StatusPanelProps {
  kind: 'loading' | 'error' | 'empty'
  title: string
  message: string
  onRetry?: () => void
}

export function StatusPanel({ kind, title, message, onRetry }: StatusPanelProps) {
  return (
    <div
      className={`flex min-h-64 items-center justify-center rounded-control px-6 py-12 text-center ${
        kind === 'error' ? 'bg-red-50 text-danger' : 'bg-paper text-ink'
      }`}
      role={kind === 'error' ? 'alert' : 'status'}
      aria-live="polite"
    >
      <div className="max-w-md">
        {kind === 'loading' && (
          <span
            className="mx-auto mb-5 block h-7 w-7 animate-spin rounded-full border-2 border-line border-t-atlas motion-reduce:animate-none"
            aria-hidden="true"
          />
        )}
        <h3 className="text-lg font-bold">{title}</h3>
        <p className="mt-2 leading-relaxed text-current">{message}</p>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="mt-5 rounded-control bg-atlas px-4 py-3 font-bold text-white hover:bg-atlas-deep disabled:cursor-not-allowed disabled:opacity-60"
          >
            Réessayer
          </button>
        )}
      </div>
    </div>
  )
}
