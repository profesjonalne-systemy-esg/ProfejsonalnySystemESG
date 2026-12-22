import { ChevronDown, FileText } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useParams } from 'react-router';
import { useApi } from '../../api/useApi';
import { DocumentText } from './DocumentText';
import { Dropzone } from './Dropzone';
import { STATUS_LABELS, STATUS_STYLES, type DocumentItem } from './types';
import { uploadFiles } from './upload';
import { UploadProgress, type UploadState } from './UploadProgress';

function fileSize(bytes: number | null): string {
  if (bytes === null) return '';
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  return kb < 1024 ? `${Math.round(kb)} KB` : `${(kb / 1024).toLocaleString('pl-PL', { maximumFractionDigits: 1 })} MB`;
}

function pagesLabel(n: number): string {
  if (n === 1) return '1 strona';
  const lastTwo = n % 100;
  return n % 10 >= 2 && n % 10 <= 4 && (lastTwo < 12 || lastTwo > 14) ? `${n} strony` : `${n} stron`;
}

export function DocumentsPage() {
  const { projectId = '' } = useParams();
  const { data, error: loadError, loading, reload } = useApi<DocumentItem[]>(`/projects/${projectId}/documents`);
  const [upload, setUpload] = useState<UploadState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);
  const uploading = upload?.phase === 'sending';
  const reading = data?.some((doc) => doc.status === 'processing') ?? false;

  // serwer odczytuje tekst w tle: dopóki coś jest w trakcie, odświeżamy listę co 1,5 s
  useEffect(() => {
    if (!reading) return;
    const timer = setTimeout(reload, 1500);
    return () => clearTimeout(timer);
  }, [reading, data, reload]);

  const handleFiles = async (files: File[]) => {
    const names = files.map((file) => file.name);
    setUpload({ phase: 'sending', percent: 0, names });
    setError(null);
    try {
      await uploadFiles(projectId, files, (percent) => setUpload({ phase: 'sending', percent, names }));
      setUpload({ phase: 'done', names });
      reload();
    } catch (err) {
      setUpload(null);
      setError(err instanceof Error ? err.message : 'Nie udało się wgrać plików.');
    }
  };

  return (
    <div className="mx-auto max-w-5xl p-6 md:p-10">
      <h1 className="text-3xl font-bold tracking-tight text-navy">Dokumenty źródłowe</h1>
      <p className="mt-2 mb-6 text-slate-500">Wgraj faktury, karty odpadów, statystyki BHP i dane kadrowe.</p>
      <Dropzone disabled={uploading} onFiles={handleFiles} />
      {upload && <UploadProgress state={upload} />}
      {(error ?? loadError) && (
        <p role="alert" className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {error ?? loadError}
        </p>
      )}
      <ul className="mt-6 divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
        {loading && <li className="p-5 text-slate-500">Wczytywanie…</li>}
        {data?.length === 0 && <li className="p-5 text-slate-500">Nie ma jeszcze żadnych dokumentów.</li>}
        {data?.map((doc) => {
          const open = openId === doc.id;
          return (
            <li key={doc.id} className="p-4">
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <FileText className="h-5 w-5 shrink-0 text-slate-400" aria-hidden />
                <span className="min-w-0 grow truncate font-medium">{doc.filename}</span>
                <span className="text-sm text-slate-500">
                  {fileSize(doc.size_bytes)}
                  {doc.page_count > 0 && ` · ${pagesLabel(doc.page_count)}`}
                </span>
                <span className={`rounded-full px-3 py-1 text-xs font-bold ${STATUS_STYLES[doc.status]}`}>
                  {STATUS_LABELS[doc.status]}
                </span>
                {doc.page_count > 0 && (
                  <button
                    type="button"
                    aria-expanded={open}
                    onClick={() => setOpenId(open ? null : doc.id)}
                    className="flex cursor-pointer items-center gap-1 text-sm font-semibold text-brand-dark hover:underline"
                  >
                    Tekst
                    <ChevronDown className={`h-4 w-4 transition ${open ? 'rotate-180' : ''}`} aria-hidden />
                  </button>
                )}
              </div>
              {doc.status === 'failed' && doc.error && <p className="mt-2 pl-9 text-sm text-red-700">{doc.error}</p>}
              {open && (
                <div className="mt-3 pl-9">
                  <DocumentText documentId={doc.id} />
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
