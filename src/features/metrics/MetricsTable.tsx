import { Check, TriangleAlert } from 'lucide-react';
import type { Metric } from './types';

interface Props {
  metrics: Metric[];
  busyId: number | null;
  onApprove: (metric: Metric) => void;
}

const number = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 2 });

export function MetricsTable({ metrics, busyId, onApprove }: Props) {
  if (metrics.length === 0) return <p className="p-6 text-slate-500">Brak wskaźników w tej kategorii.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[760px] text-left text-sm">
        <thead className="bg-slate-50 text-xs tracking-wide text-slate-500 uppercase">
          <tr>
            <th className="px-5 py-3 font-semibold">Wskaźnik</th>
            <th className="px-5 py-3 text-right font-semibold">Wartość</th>
            <th className="px-5 py-3 font-semibold">Źródło</th>
            <th className="px-5 py-3 font-semibold">Pewność</th>
            <th className="px-5 py-3 font-semibold">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {metrics.map((metric) => (
            <tr key={metric.id}>
              <td className="px-5 py-4">
                <p className="font-semibold text-slate-900">{metric.name}</p>
                <p className="text-slate-500">{metric.indicator}</p>
              </td>
              <td className="px-5 py-4 text-right whitespace-nowrap">
                <span className="text-base font-bold">{number.format(metric.value)}</span>{' '}
                <span className="text-slate-500">{metric.unit}</span>
              </td>
              <td className="max-w-xs px-5 py-4">
                <p>
                  {metric.document_name ?? 'Wprowadzono ręcznie'}
                  {metric.page !== null && `, s. ${metric.page}`}
                </p>
                {metric.quote && <p className="text-slate-500">„{metric.quote}”</p>}
                {!metric.quote_verified && (
                  <p className="mt-1 flex items-center gap-1 font-semibold text-amber-700">
                    <TriangleAlert className="h-4 w-4" aria-hidden /> Cytat niepotwierdzony
                  </p>
                )}
              </td>
              <td className="px-5 py-4">
                {metric.confidence === null ? '—' : `${Math.round(metric.confidence * 100)}%`}
              </td>
              <td className="px-5 py-4">
                {metric.status === 'approved' ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-brand-soft px-3 py-1 text-xs font-bold text-brand-dark">
                    <Check className="h-3.5 w-3.5" aria-hidden /> Zatwierdzony
                  </span>
                ) : (
                  <button
                    type="button"
                    disabled={busyId === metric.id}
                    onClick={() => onApprove(metric)}
                    className="cursor-pointer rounded-lg bg-brand px-3 py-1.5 font-semibold text-white transition hover:bg-brand-dark disabled:opacity-60"
                  >
                    Zatwierdź
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
