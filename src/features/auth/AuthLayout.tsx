import { CircleCheck, Eye, EyeOff, ShieldCheck } from 'lucide-react';
import { useId, useState, type InputHTMLAttributes, type ReactNode } from 'react';
import { Link } from 'react-router';
import { Logo } from '../../components/Logo';

const FEATURES = [
  'Ekstrakcja tekstu z plików PDF, XLSX, DOCX oraz TXT',
  'Wskaźniki GRI wyciągane przez AI, z ręczną weryfikacją',
  'Szkic raportu w edytorze i eksport do PDF/DOCX',
];

/** Układ ekranów logowania i rejestracji według makiety: formularz po lewej, opis po prawej. */
export function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="grid min-h-screen bg-white font-sans text-slate-900 lg:grid-cols-2">
      <main className="flex flex-col px-6 py-8 sm:px-12 lg:px-20">
        <Link to="/" className="w-fit" aria-label="Strona główna">
          <Logo />
        </Link>
        <div className="my-auto w-full max-w-md py-10">
          <p className="text-sm font-bold tracking-[0.14em] text-brand uppercase">Platforma ESG dla budownictwa</p>
          <h1 className="mt-3 text-4xl font-bold tracking-tight text-navy">{title}</h1>
          <p className="mt-3 text-lg text-slate-500">{subtitle}</p>
          <div className="mt-8">{children}</div>
        </div>
        <p className="text-sm text-slate-400">© {new Date().getFullYear()} BuildESG</p>
      </main>
      <aside className="hidden flex-col justify-center bg-navy px-16 text-white lg:flex">
        <p className="flex w-fit items-center gap-3 rounded-xl border border-white/15 px-4 py-3 text-sm text-slate-200">
          <ShieldCheck className="h-5 w-5 text-brand-light" aria-hidden />
          Pełny ślad rewizyjny każdego wskaźnika
        </p>
        <p className="mt-12 text-sm font-bold tracking-[0.14em] text-brand-light uppercase">Od dokumentu do raportu</p>
        <p className="mt-4 max-w-xl text-5xl leading-tight font-bold tracking-tight">
          Od surowych plików budowy do gotowego szkicu raportu ESG
        </p>
        <ul className="mt-10 space-y-5">
          {FEATURES.map((feature) => (
            <li key={feature} className="flex items-center gap-4 text-slate-200">
              <CircleCheck className="h-7 w-7 shrink-0 text-brand-light" aria-hidden />
              {feature}
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string | null;
}

/** Pole formularza z etykietą i komunikatem błędu. Pole hasła ma przycisk „pokaż”. */
export function Field({ label, error, type = 'text', ...input }: FieldProps) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const isPassword = type === 'password';
  return (
    <div>
      <label htmlFor={id} className="mb-2 block font-semibold text-slate-700">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={isPassword && visible ? 'text' : type}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-error` : undefined}
          className={`w-full rounded-xl border bg-white px-4 py-3 text-base outline-none transition placeholder:text-slate-400 focus:border-brand focus:ring-4 focus:ring-brand/15 ${
            error ? 'border-red-400' : 'border-slate-300'
          } ${isPassword ? 'pr-12' : ''}`}
          {...input}
        />
        {isPassword && (
          <button
            type="button"
            onClick={() => setVisible((v) => !v)}
            aria-label={visible ? 'Ukryj hasło' : 'Pokaż hasło'}
            className="absolute inset-y-0 right-0 flex w-12 cursor-pointer items-center justify-center text-slate-500 hover:text-slate-800"
          >
            {visible ? <EyeOff className="h-5 w-5" aria-hidden /> : <Eye className="h-5 w-5" aria-hidden />}
          </button>
        )}
      </div>
      {error && (
        <p id={`${id}-error`} className="mt-1.5 text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}

export function SubmitButton({ busy, children }: { busy: boolean; children: ReactNode }) {
  return (
    <button
      type="submit"
      disabled={busy}
      className="w-full cursor-pointer rounded-xl bg-brand px-4 py-3.5 text-base font-bold text-white shadow-lg shadow-brand/20 transition hover:bg-brand-dark disabled:cursor-wait disabled:opacity-70"
    >
      {children}
    </button>
  );
}

export function FormError({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
      {message}
    </p>
  );
}
