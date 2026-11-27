import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Shield, Cookie, Mail, Download, Trash2, FileText, ChevronRight } from 'lucide-react';
import { toast } from 'sonner';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { legalApi, type ConsentState, type PrivacyRequestDTO } from '@/api';
import { useCookieConsent } from '@/contexts/CookieConsentContext';

/**
 * Privacy Center (authenticated). Lets users:
 *  - view/toggle consent purposes (marketing, AI personalization)
 *  - reopen cookie preferences
 *  - submit + track privacy requests (access/export/deletion/correction/withdrawal/complaint)
 *  - jump to the Legal Center
 * Bilingual, RTL-safe. No private data is exposed to the public.
 */
export default function PrivacyCenter() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { openPreferences } = useCookieConsent();

  const [consents, setConsents] = useState<ConsentState[]>([]);
  const [requests, setRequests] = useState<PrivacyRequestDTO[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([legalApi.getConsent(), legalApi.listPrivacyRequests()])
      .then(([c, r]) => {
        if (c.status === 'fulfilled') setConsents(c.value.data);
        if (r.status === 'fulfilled') setRequests(r.value.data);
      })
      .finally(() => setLoading(false));
  }, []);

  const toggleConsent = async (code: string, granted: boolean) => {
    setConsents((prev) => prev.map((c) => (c.code === code ? { ...c, granted } : c)));
    try {
      await legalApi.updateConsent(code, granted);
      toast.success(t('privacyCenter.saved'));
    } catch {
      setConsents((prev) => prev.map((c) => (c.code === code ? { ...c, granted: !granted } : c)));
      toast.error(t('privacyCenter.saveFailed'));
    }
  };

  const submitRequest = async (type: string) => {
    try {
      const res = await legalApi.createPrivacyRequest({ request_type: type });
      setRequests((prev) => [res.data, ...prev]);
      toast.success(t('privacyCenter.requestSubmitted'));
    } catch {
      toast.error(t('privacyCenter.requestFailed'));
    }
  };

  const requestTypes = [
    { type: 'access', icon: FileText, label: t('privacyCenter.req.access') },
    { type: 'export', icon: Download, label: t('privacyCenter.req.export') },
    { type: 'deletion', icon: Trash2, label: t('privacyCenter.req.deletion') },
    { type: 'complaint', icon: Mail, label: t('privacyCenter.req.complaint') },
  ];

  return (
    <div className="min-h-screen">
      <SEO title={t('privacyCenter.seoTitle')} description={t('privacyCenter.seoDesc')} url="/privacy-center" />
      <div className="container mx-auto px-6 md:px-8 py-8 max-w-3xl">
        <nav aria-label="Breadcrumb" className="mb-4">
          <ol className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <li><Link to="/dashboard" className="hover:text-foreground">{t('nav.dashboard')}</Link></li>
            <li aria-hidden="true"><ChevronRight className="h-3.5 w-3.5 rtl:rotate-180" /></li>
            <li className="text-foreground font-medium">{t('privacyCenter.title')}</li>
          </ol>
        </nav>

        <div className="flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
            <Shield className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-2xl font-bold text-foreground">{t('privacyCenter.title')}</h1>
            <p className="text-sm text-muted-foreground">{t('privacyCenter.subtitle')}</p>
          </div>
        </div>

        {/* Consent preferences */}
        <section className="mt-8">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground mb-3">
            {t('privacyCenter.consentTitle')}
          </h2>
          <div className="space-y-3">
            {loading ? (
              [...Array(2)].map((_, i) => <div key={i} className="h-16 rounded-xl bg-muted animate-pulse" />)
            ) : consents.length === 0 ? (
              <p className="text-sm text-muted-foreground">{t('privacyCenter.noConsent')}</p>
            ) : (
              consents.map((c) => (
                <div key={c.code} className="flex items-center justify-between gap-4 rounded-xl border border-border bg-card p-4">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-foreground">{isAr ? c.name_ar || c.name : c.name}</p>
                    {!c.optional && <p className="text-xs text-muted-foreground">{t('privacyCenter.required')}</p>}
                  </div>
                  <Switch
                    checked={c.granted}
                    disabled={!c.optional}
                    onCheckedChange={(v) => toggleConsent(c.code, v)}
                  />
                </div>
              ))
            )}
          </div>
        </section>

        {/* Cookie preferences */}
        <section className="mt-8">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground mb-3">
            {t('privacyCenter.cookiesTitle')}
          </h2>
          <div className="flex items-center justify-between gap-4 rounded-xl border border-border bg-card p-4">
            <div className="flex items-center gap-3">
              <Cookie className="h-5 w-5 text-primary" aria-hidden="true" />
              <p className="text-sm text-muted-foreground">{t('privacyCenter.cookiesBody')}</p>
            </div>
            <Button size="sm" variant="outline" onClick={openPreferences}>{t('privacyCenter.manageCookies')}</Button>
          </div>
        </section>

        {/* Privacy requests */}
        <section className="mt-8">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground mb-3">
            {t('privacyCenter.requestsTitle')}
          </h2>
          <p className="text-sm text-muted-foreground mb-3">{t('privacyCenter.requestsBody')}</p>
          <div className="grid gap-2 sm:grid-cols-2">
            {requestTypes.map(({ type, icon: Icon, label }) => (
              <Button key={type} variant="outline" className="justify-start gap-2" onClick={() => submitRequest(type)}>
                <Icon className="h-4 w-4" aria-hidden="true" />
                {label}
              </Button>
            ))}
          </div>

          {requests.length > 0 && (
            <div className="mt-5 space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{t('privacyCenter.yourRequests')}</p>
              {requests.map((r) => (
                <div key={r.id} className="flex items-center justify-between rounded-lg border border-border bg-background/50 px-3 py-2 text-sm">
                  <span className="text-foreground">{t(`privacyCenter.req.${r.request_type}`, r.request_type)}</span>
                  <span className="text-xs text-muted-foreground">{r.status} · {new Date(r.created_at).toLocaleDateString()}</span>
                </div>
              ))}
            </div>
          )}
          <p className="mt-3 text-xs text-muted-foreground">{t('privacyCenter.requestsNote')}</p>
          <p className="mt-2 text-xs text-muted-foreground">{t('privacyCenter.coachChatsNote')}</p>
        </section>

        <div className="mt-8 border-t border-border pt-5">
          <Link to="/legal" className="inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline">
            {t('privacyCenter.viewPolicies')}
            <ChevronRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </div>
  );
}
