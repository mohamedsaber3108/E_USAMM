import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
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
          onClick={() => setCurrent(null)}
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

  return (
    <div>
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
