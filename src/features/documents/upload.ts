import { ApiError, tokenStore } from '../../api/client';
import type { DocumentItem } from './types';

/**
 * Wysyła pliki przez XMLHttpRequest, bo fetch nie podaje postępu wysyłania.
 * onProgress dostaje procent wysłanych bajtów (0–100).
 */
export function uploadFiles(
  projectId: string,
  files: File[],
  onProgress: (percent: number) => void,
): Promise<DocumentItem[]> {
  const form = new FormData();
  files.forEach((file) => form.append('files', file));

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `/api/projects/${projectId}/documents`);
    const token = tokenStore.get();
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`);
    xhr.responseType = 'json';

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && e.total > 0) onProgress(Math.min(100, Math.round((e.loaded / e.total) * 100)));
    };
    xhr.onload = () => {
      const body = xhr.response as { detail?: unknown } | DocumentItem[] | null;
      if (xhr.status >= 200 && xhr.status < 300) {
        onProgress(100);
        resolve((body ?? []) as DocumentItem[]);
        return;
      }
      const detail = body && !Array.isArray(body) ? body.detail : null;
      reject(new ApiError(xhr.status, typeof detail === 'string' ? detail : 'Nie udało się wgrać plików.'));
    };
    xhr.onerror = () => reject(new ApiError(0, 'Brak połączenia z serwerem.'));
    xhr.send(form);
  });
}
