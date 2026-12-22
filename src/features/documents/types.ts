export interface DocumentItem {
  id: number;
  filename: string;
  status: 'uploaded' | 'processing' | 'processed' | 'failed';
  size_bytes: number | null;
  error: string | null;
  uploaded_at: string;
  page_count: number;
}

/** Tekst jednej strony odczytany z pliku (US 3.3). */
export interface DocumentPage {
  page: number;
  label: string;
  text: string;
  is_ocr: boolean;
}

export const STATUS_LABELS: Record<DocumentItem['status'], string> = {
  uploaded: 'Wgrany',
  processing: 'Odczytywanie tekstu…',
  processed: 'Przetworzony',
  failed: 'Błąd',
};

export const STATUS_STYLES: Record<DocumentItem['status'], string> = {
  uploaded: 'bg-slate-100 text-slate-600',
  processing: 'bg-amber-50 text-amber-800',
  processed: 'bg-brand-soft text-brand-dark',
  failed: 'bg-red-50 text-red-700',
};

export const ACCEPTED = ['.pdf', '.xlsx', '.docx', '.txt'];
