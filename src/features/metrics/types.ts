export type Pillar = 'E' | 'S' | 'G';

export interface Metric {
  id: number;
  indicator: string;
  pillar: Pillar;
  name: string;
  value: number;
  unit: string;
  document_name: string | null;
  page: number | null;
  quote: string | null;
  quote_verified: boolean;
  confidence: number | null;
  status: 'pending' | 'approved' | 'rejected';
}

export const PILLARS: { key: Pillar; label: string }[] = [
  { key: 'E', label: 'Środowisko (E)' },
  { key: 'S', label: 'Społeczeństwo (S)' },
  { key: 'G', label: 'Ład korporacyjny (G)' },
];
