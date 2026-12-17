import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';
import Layout from './Layout';

export function FullPageLoading() {
  const { t } = useI18n();
  return (
    <div className="flex min-h-screen items-center justify-center p-6" role="status" aria-live="polite">
      <div className="card flex items-center gap-3">
        <span aria-hidden="true" className="h-5 w-5 animate-spin rounded-full border-2 border-calm-300 border-t-calm-700" />
        <span className="font-medium text-calm-800">{t('loading')}</span>
      </div>
    </div>
  );
}

export default function ProtectedRoute() {
  const { user, loading } = useAuth();
  if (loading) return <FullPageLoading />;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <Layout>
      <Outlet />
    </Layout>
  );
}
