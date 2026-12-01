import { useState } from 'react';
import { useParams } from 'react-router';
import { api } from '../../api/client';
import { useApi } from '../../api/useApi';
import { MetricsTable } from './MetricsTable';
import { PILLARS, type Metric, type Pillar } from './types';

export function MetricsPage() {
  const { projectId = '' } = useParams();
  const path = `/projects/${projectId}/metrics`;
  const { data, error: loadError, loading, reload } = useApi<Metric[]>(path);
  const [tab, setTab] = useState<Pillar>('E');
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const metrics = data ?? [];
  const approved = metrics.filter((m) => m.status === 'approved').length;

  const approve = async (metric: Metric) => {
    setBusyId(metric.id);
    setError(null);
    try {
      await api(`${path}/${metric.id}/approve`, { method: 'POST' });
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Nie udało się zatwierdzić.');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="mx-auto max-w-6xl p-6 md:p-10">
      <h1 className="text-3xl font-bold tracking-tight text-navy">Weryfikacja wskaźników</h1>
      <p className="mt-2 mb-6 text-slate-500">
        {loading ? 'Wczytywanie…' : `Zatwierdzono ${approved} z ${metrics.length}.`}
      </p>
      {(error ?? loadError) && (
        <p role="alert" className="mb-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {error ?? loadError}
        </p>
      )}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div role="tablist" className="flex flex-wrap gap-1 border-b border-slate-200 px-3 pt-2">
          {PILLARS.map(({ key, label }) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={tab === key}
              onClick={() => setTab(key)}
              className={`cursor-pointer border-b-2 px-4 py-3 font-semibold ${
                tab === key ? 'border-brand text-brand-dark' : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
            >
              {label} <span className="text-slate-400">{metrics.filter((m) => m.pillar === key).length}</span>
            </button>
          ))}
        </div>
        {data && <MetricsTable metrics={metrics.filter((m) => m.pillar === tab)} busyId={busyId} onApprove={approve} />}
      </div>
    </div>
  );
}
