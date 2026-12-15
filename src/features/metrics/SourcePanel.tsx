import { CircleCheck, FileSearch, TriangleAlert } from 'lucide-react';
import { useEffect, useRef } from 'react';
import { useApi } from '../../api/useApi';
import type { Metric, MetricSource } from './types';

const number = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 2 });

interface Props {
  projectId: string;
  metric: Metric | null;
}

/** US 5.2: prawa połowa ekranu, podgląd strony źródłowej z zaznaczonym cytatem. */
export function SourcePanel({ projectId, metric }: Props) {
  const { data, error, loading } = useApi<MetricSource>(
    metric ? `/projects/${projectId}/metrics/${metric.id}/source` : null,
  );
  const mark = useRef<HTMLElement>(null);

  useEffect(() => {
    mark.current?.scrollIntoView({ block: 'nearest' });
  }, [data]);

  if (!metric) {
    return (
      <aside className="flex min-h-80 flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-slate-500">
        <FileSearch className="h-8 w-8 text-slate-400" aria-hidden />
        <p className="mt-3">Kliknij wskaźnik, aby zobaczyć miejsce w dokumencie źródłowym.</p>
      </aside>
    );
  }

  return (
    <aside aria-label="Dokument źródłowy" className="flex flex-col rounded-xl border border-slate-200 bg-white">
      <header className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
        <div className="min-w-0">
          <h2 className="font-bold text-slate-900">{metric.name}</h2>
          <p className="text-sm text-slate-500">
            {metric.indicator}
            {data?.document_name && ` · ${data.document_name}`}
            {data?.page_label && `, ${data.page_label.toLowerCase()}`}
          </p>
        </div>
        {data &&
          data.parts.length > 0 &&
          (data.quote_found ? (
            <span className="inline-flex items-center gap-1 rounded-full bg-brand-soft px-3 py-1 text-xs font-bold text-brand-dark">
              <CircleCheck className="h-3.5 w-3.5" aria-hidden /> Cytat odnaleziony
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
              <TriangleAlert className="h-3.5 w-3.5" aria-hidden /> Nie znaleziono cytatu na stronie
            </span>
          ))}
      </header>

      <div className="m-4 max-h-[55vh] min-h-48 overflow-auto rounded-lg border border-slate-200 p-5 shadow-sm">
        {loading && <p className="text-slate-500">Wczytywanie źródła…</p>}
        {error && (
          <p role="alert" className="text-red-700">
            {error}
          </p>
        )}
        {data && data.parts.length === 0 && (
          <p className="text-slate-500">
            {data.document_name
              ? 'Tekst tej strony nie został jeszcze odczytany.'
              : 'Wartość wprowadzona ręcznie, bez dokumentu źródłowego.'}
          </p>
        )}
        {data && data.parts.length > 0 && (
          <p className="font-serif text-sm leading-7 whitespace-pre-wrap text-slate-800">
            {data.parts.map((part, i) =>
              part.highlight ? (
                <mark key={i} ref={mark} className="rounded bg-amber-100 px-1 font-bold text-slate-900 outline-2 outline-amber-400">
                  {part.text}
                </mark>
              ) : (
                <span key={i}>{part.text}</span>
              ),
            )}
          </p>
        )}
        {data && !data.quote_found && data.quote && (
          <p className="mt-4 border-t border-slate-100 pt-3 text-sm text-slate-500">Cytat zapisany przy wskaźniku: „{data.quote}”</p>
        )}
      </div>

      <dl className="grid grid-cols-3 gap-3 px-5 pb-5 text-sm">
        <div>
          <dt className="text-xs font-bold text-slate-500">Wartość</dt>
          <dd className="mt-1 rounded-lg border border-slate-200 px-3 py-2">{number.format(metric.value)}</dd>
        </div>
        <div>
          <dt className="text-xs font-bold text-slate-500">Jednostka</dt>
          <dd className="mt-1 rounded-lg border border-slate-200 px-3 py-2">{metric.unit}</dd>
        </div>
        <div>
          <dt className="text-xs font-bold text-slate-500">Standard GRI</dt>
          <dd className="mt-1 rounded-lg border border-slate-200 px-3 py-2">{metric.indicator}</dd>
        </div>
      </dl>
    </aside>
  );
}
