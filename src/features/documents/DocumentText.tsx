import { useApi } from '../../api/useApi';
import type { DocumentPage } from './types';

/** Podgląd odczytanego tekstu, strona po stronie. */
export function DocumentText({ documentId }: { documentId: number }) {
  const { data, error, loading } = useApi<DocumentPage[]>(`/documents/${documentId}/pages`);
  if (loading) return <p className="text-sm text-slate-500">Wczytywanie tekstu…</p>;
  if (error) return <p className="text-sm text-red-700">{error}</p>;
  return (
    <ol className="space-y-3">
      {data?.map((page) => (
        <li key={page.page} className="rounded-lg border border-slate-200 bg-slate-50">
          <p className="border-b border-slate-200 px-4 py-2 text-xs font-bold text-slate-500">{page.label}</p>
          <pre className="max-h-64 overflow-auto px-4 py-3 font-sans text-sm whitespace-pre-wrap text-slate-700">
            {page.text}
          </pre>
        </li>
      ))}
    </ol>
  );
}
