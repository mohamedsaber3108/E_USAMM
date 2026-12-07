import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { CheckCircle2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { drillApi, type DrillInstance, type DrillTemplate } from '@/api';
import ItemView from './ItemView';

export default function DrillTab({ templates }: { templates: DrillTemplate[] }) {
  const { t } = useTranslation();
  const [current, setCurrent] = useState<DrillInstance | null>(null);
  const [code, setCode] = useState('');

  const next = useMutation({
    mutationFn: async (tpl: string) => (await drillApi.next(tpl)).data,
    onSuccess: (inst) => setCurrent(inst),
  });

  // Hidden when the route fails (flag off, older server) or has nothing to show.
  const daily = useQuery({
    queryKey: ['drill-daily'],
    queryFn: async () => (await drillApi.daily()).data,
    retry: false,
  });

  const start = (tpl: string) => {
    setCode(tpl);
    next.mutate(tpl);
  };

  if (current) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <button
          type="button"
          className="text-sm font-medium text-primary hover:underline"
          onClick={() => {
            setCurrent(null);
            void daily.refetch();
          }}
        >
          {t('practice.drill.back')}
        </button>
        {/* key: a new instance gets a fresh screen, with no old answer or feedback */}
        <ItemView key={current.id} instance={current} onNext={() => next.mutate(code)} />
        {next.isError && (
          <p role="alert" className="text-sm text-destructive">
            {t('practice.drill.error')}
          </p>
        )}
      </div>
    );
  }

  if (templates.length === 0) {
    return <div className="py-16 text-center text-muted-foreground">{t('practice.drill.empty')}</div>;
  }

  const today = daily.data && daily.data.items.length > 0 ? daily.data : null;

  return (
    <div>
      {today && (
        <section aria-labelledby="daily-drill-title" data-testid="daily-drill" className="mb-8 rounded-2xl border border-primary/30 bg-primary/5 p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="daily-drill-title" className="text-lg font-bold text-foreground">
              {t('practice.drill.today')}
            </h2>
            <p className="text-sm font-medium text-primary" data-testid="daily-progress">
              {t('practice.drill.todayProgress', { done: today.completed, total: today.items.length })}
            </p>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">{t('practice.drill.todayIntro')}</p>
          <ol className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {today.items.map((item) => (
              <li key={item.code}>
                <button
                  type="button"
                  onClick={() => start(item.code)}
                  disabled={next.isPending}
                  className="flex h-full w-full flex-col rounded-xl border border-border bg-card p-4 text-start transition-colors hover:border-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  <span className="flex items-center justify-between gap-2 text-xs font-semibold text-primary">
                    {t(`practice.drill.reason.${item.reason}`)}
                    {item.done && (
                      <span className="inline-flex items-center gap-1 text-success">
                        <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                        {t('practice.drill.doneToday')}
                      </span>
                    )}
                  </span>
                  <span className="mt-2 font-semibold text-foreground">{item.title}</span>
                </button>
              </li>
            ))}
          </ol>
        </section>
      )}
      <p className="mb-4 text-sm text-muted-foreground">{t('practice.drill.intro')}</p>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {templates.map((tpl) => (
          <button
            key={tpl.code}
            type="button"
            onClick={() => start(tpl.code)}
            disabled={next.isPending}
            className="flex flex-col rounded-2xl border border-border bg-card p-5 text-start shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            <span className="text-xs font-semibold text-primary">{t(`practice.drill.family.${tpl.family}`)}</span>
            <span className="mt-2 font-semibold text-foreground">{tpl.title}</span>
            {tpl.estimated_seconds ? (
              <span className="mt-auto pt-4 text-xs text-muted-foreground">
                {t('practice.drill.minutes', { count: Math.max(1, Math.round(tpl.estimated_seconds / 60)) })}
              </span>
            ) : null}
          </button>
        ))}
      </div>
      {next.isError && (
        <p role="alert" className="mt-4 text-sm text-destructive">
          {t('practice.drill.error')}
        </p>
      )}
    </div>
  );
}
