import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { AuthLayout, Field, FormError, SubmitButton } from './AuthLayout';
import { afterLoginPath, useAuth } from './context';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!email.trim() || !password) {
      setError('Wpisz e-mail i hasło.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await login(email.trim(), password);
      navigate(afterLoginPath(location.state), { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Nie udało się zalogować.');
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      title="Zaloguj się do platformy"
      subtitle="Automatyzacja ekstrakcji danych ESG i generowania raportów GRI dla budownictwa."
    >
      <form onSubmit={submit} noValidate className="space-y-5">
        <Field
          label="Adres e-mail służbowy"
          type="email"
          autoComplete="email"
          placeholder="jan.kowalski@firma-budowlana.pl"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Field
          label="Hasło"
          type="password"
          autoComplete="current-password"
          placeholder="Wpisz swoje hasło"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <FormError message={error} />
        <SubmitButton busy={busy}>{busy ? 'Logowanie…' : 'Zaloguj się'}</SubmitButton>
      </form>
      <p className="mt-8 border-t border-slate-200 pt-6 text-slate-500">
        Nie masz konta?{' '}
        <Link to="/register" className="font-bold text-brand-dark hover:underline">
          Zarejestruj się
        </Link>
      </p>
    </AuthLayout>
  );
}
