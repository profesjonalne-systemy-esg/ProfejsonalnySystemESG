import { CircleCheck, LoaderCircle } from 'lucide-react';

export type UploadState = { phase: 'sending'; percent: number; names: string[] } | { phase: 'done'; names: string[] };

function plural(n: number): string {
  if (n === 1) return 'plik';
  const tens = n % 100;
  return n % 10 >= 2 && n % 10 <= 4 && (tens < 12 || tens > 14) ? 'pliki' : 'plików';
}

function describe(names: string[]): string {
  return names.length === 1 ? names[0] : `${names.length} ${plural(names.length)}`;
}

/** US 3.2: postęp wysyłania, a po zakończeniu informacja o sukcesie. */
export function UploadProgress({ state }: { state: UploadState }) {
  if (state.phase === 'done') {
    return (
      <p
        role="status"
        className="mt-4 flex items-center gap-2 rounded-lg bg-brand-soft px-4 py-3 text-sm font-semibold text-brand-dark"
      >
        <CircleCheck className="h-5 w-5 shrink-0" aria-hidden />
        Wgrano pomyślnie: {describe(state.names)}.
      </p>
    );
  }

  // 100% wysłane, ale serwer jeszcze zapisuje pliki i nie odpowiedział
  const saving = state.percent >= 100;
  return (
    <div className="mt-4 rounded-lg border border-slate-200 bg-white px-4 py-3">
      <div className="flex items-center justify-between gap-4 text-sm">
        <span className="flex min-w-0 items-center gap-2 font-semibold text-slate-800">
          <LoaderCircle className="h-4 w-4 shrink-0 animate-spin text-brand" aria-hidden />
          <span className="truncate">
            {saving ? 'Zapisywanie na serwerze…' : `Wysyłanie: ${describe(state.names)}`}
          </span>
        </span>
        <span className="text-slate-500 tabular-nums">{state.percent}%</span>
      </div>
      <div
        role="progressbar"
        aria-label="Postęp wysyłania plików"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={state.percent}
        className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100"
      >
        <div
          className="h-full rounded-full bg-brand transition-[width] duration-200"
          style={{ width: `${state.percent}%` }}
        />
      </div>
    </div>
  );
}
