import { Navigate, Outlet, useLocation } from 'react-router';
import { useAuth } from './context';

/** Podstrony tylko dla zalogowanych. Po zalogowaniu wracamy na stronę, którą ktoś chciał otworzyć. */
export function ProtectedRoute() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === 'loading') return <p className="p-8 text-slate-500">Wczytywanie…</p>;
  return status === 'user' ? <Outlet /> : <Navigate to="/login" replace state={{ from: location.pathname }} />;
}
