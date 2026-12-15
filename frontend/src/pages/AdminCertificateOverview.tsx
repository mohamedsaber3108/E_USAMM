import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { pageDir } from '@/lib/pageDir';
import { certErrorText, programCertsApi } from '@/api/programCerts';

// Cross-program certificate overview (RQ-082, P19-A6-T5). Staff only; the API answers 404 while
// PROGRAMS_CERT_RULES_ENABLED is off. A sponsor group under the minimum size arrives without numbers
// and is shown as a note, never as zeros.

const httpStatus = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;

export default function AdminCertificateOverview() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const q = useQuery({
    queryKey: ['cert-overview'],
    queryFn: async () => (await programCertsApi.overview()).data,
    retry: false,
  });
  const st = httpStatus(q.error);
  const d = q.data;

  return (
    <div className="container mx-auto px-4 py-8" dir={pageDir(i18n.language)} data-testid="cert-overview">
      <SEO title={t('programCerts.overviewTitle')} description={t('programCerts.overviewTitle')} url="/admin/programs/certificates/overview" />
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <h1 className="text-2xl font-bold">{t('programCerts.overviewTitle')}</h1>
        <Link to="/admin/programs/certificates" className="text-teal-700 underline">{t('programCerts.approvalLink')}</Link>
      </div>

      {q.isLoading ? (
        <p>{t('programCerts.loading')}</p>
      ) : st === 404 ? (
        <p data-testid="cert-off">{t('programCerts.notOn')}</p>
      ) : st === 403 ? (
        <p>{t('programCerts.staffOnly')}</p>
      ) : q.error || !d ? (
        <p role="alert" className="text-red-600">{certErrorText(q.error, isAr, t('programCerts.loadError'))}</p>
      ) : (
        <>
          <h2 className="text-lg font-semibold mb-2">{t('programCerts.programsTitle')}</h2>
          {d.programs.length === 0 ? (
            <p>{t('programCerts.noPrograms')}</p>
          ) : (
            <table className="w-full text-sm mb-8">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{t('programCerts.program')}</th>
                  <th className="text-start py-2">{t('programCerts.enrolled')}</th>
                  <th className="text-start py-2">{t('programCerts.completed')}</th>
                  <th className="text-start py-2">{t('programCerts.issued')}</th>
                  <th className="text-start py-2">{t('programCerts.revoked')}</th>
                  <th className="text-start py-2">{t('programCerts.waiting')}</th>
                </tr>
              </thead>
              <tbody>
                {d.programs.map((p) => (
                  <tr key={p.program} className="border-b" data-testid={`cert-prog-${p.program}`}>
                    <td className="py-2">{p.title}</td>
                    <td className="py-2">{p.enrolled}</td>
                    <td className="py-2">{p.completed}</td>
                    <td className="py-2">{p.issued}</td>
                    <td className="py-2">{p.revoked}</td>
                    <td className="py-2">{p.waiting}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {d.sponsors.length > 0 && (
            <>
              <h2 className="text-lg font-semibold mb-2">{t('programCerts.sponsorsTitle')}</h2>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-start py-2">{t('programCerts.sponsor')}</th>
                    <th className="text-start py-2">{t('programCerts.learners')}</th>
                    <th className="text-start py-2">{t('programCerts.completed')}</th>
                    <th className="text-start py-2">{t('programCerts.certificates')}</th>
                  </tr>
                </thead>
                <tbody>
                  {d.sponsors.map((s) => (
                    <tr key={s.sponsor} className="border-b" data-testid={`cert-sponsor-${s.sponsor}`}>
                      <td className="py-2">{s.name}</td>
                      {s.suppressed ? (
                        <td className="py-2 text-gray-600 dark:text-gray-300" colSpan={3}>
                          {t('programCerts.suppressed', { min: s.min_group_size ?? 5 })}
                        </td>
                      ) : (
                        <>
                          <td className="py-2">{s.learners}</td>
                          <td className="py-2">{s.completed}</td>
                          <td className="py-2">{s.certificates}</td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </>
      )}
    </div>
  );
}
