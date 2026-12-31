import { useState, type ChangeEvent, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { AuthLayout, Field, FormError, SubmitButton } from './AuthLayout';
import { useAuth } from './context';

interface Form {
  full_name: string;
  email: string;
  password: string;
  confirm: string;
}

type Errors = Partial<Record<keyof Form, string>>;

/** Te same reguły co w backendzie (schemas/auth.py), żeby błąd był widać od razu przy polu. */
function validate(form: Form): Errors {
  const errors: Errors = {};
  if (!form.full_name.trim()) errors.full_name = 'Podaj imię i nazwisko.';
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) errors.email = 'Podaj poprawny adres e-mail.';
  if (form.password.length < 8) errors.password = 'Hasło musi mieć co najmniej 8 znaków.';
  else if (!/\p{L}/u.test(form.password) || !/\d/.test(form.password))
    errors.password = 'Hasło musi zawierać literę i cyfrę.';
  else if (new TextEncoder().encode(form.password).length > 72) errors.password = 'Hasło jest za długie.';
  if (form.confirm !== form.password) errors.confirm = 'Hasła nie są takie same.';
  return errors;
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState<Form>({ full_name: '', email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState<Errors>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof Form) => (e: ChangeEvent<HTMLInputElement>) => {
    setForm((f) => ({ ...f, [key]: e.target.value }));
    setErrors((errs) => ({ ...errs, [key]: undefined }));
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length > 0) return;
    setBusy(true);
    setError(null);
    try {
      await register({ full_name: form.full_name.trim(), email: form.email.trim(), password: form.password });
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Nie udało się założyć konta.');
      setBusy(false);
    }
  };

  return (
    <AuthLayout title="Załóż konto" subtitle="Nowe konto ma rolę Specjalisty ESG. Inne role nadaje administrator.">
      <form onSubmit={submit} noValidate className="space-y-5">
        <Field
          label="Imię i nazwisko"
          autoComplete="name"
          placeholder="Jan Kowalski"
          value={form.full_name}
          onChange={set('full_name')}
          error={errors.full_name}
        />
        <Field
          label="Adres e-mail służbowy"
          type="email"
          autoComplete="email"
          placeholder="jan.kowalski@firma-budowlana.pl"
          value={form.email}
          onChange={set('email')}
          error={errors.email}
        />
        <Field
          label="Hasło"
          type="password"
          autoComplete="new-password"
          placeholder="Co najmniej 8 znaków, litera i cyfra"
          value={form.password}
          onChange={set('password')}
          error={errors.password}
        />
        <Field
          label="Powtórz hasło"
          type="password"
          autoComplete="new-password"
          value={form.confirm}
          onChange={set('confirm')}
          error={errors.confirm}
        />
        <FormError message={error} />
        <SubmitButton busy={busy}>{busy ? 'Zakładanie konta…' : 'Załóż konto'}</SubmitButton>
      </form>
      <p className="mt-8 border-t border-slate-200 pt-6 text-slate-500">
        Masz już konto?{' '}
        <Link to="/login" className="font-bold text-brand-dark hover:underline">
          Zaloguj się
        </Link>
      </p>
    </AuthLayout>
  );
}
