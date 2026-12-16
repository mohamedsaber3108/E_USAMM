import { useEffect, useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import {
  DollarSign, RefreshCcw, TrendingUp, AlertTriangle, CheckCircle2, XCircle, Receipt,
} from 'lucide-react';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import adminApi from '@/api/admin';
import { formatMoney } from '@/lib/money';
import PaymentFunnelPanel from '@/components/admin/PaymentFunnelPanel';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';

/**
 * Admin Finance Control Center. Real aggregates from
 * /payments/admin/finance/* — no fake analytics. Server enforces finance
 * permissions; non-permitted admins get 403 (surfaced honestly).
 */

interface Overview {
  gross_minor: number;
  refunded_minor: number;
  net_minor: number;
  orders_total: number;
  orders_paid: number;
  orders_failed: number;
  refunds_total: number;
  refunds_pending: number;
  by_currency: { currency: string; gross_minor: number; count: number }[];
  by_provider: { provider: string; gross_minor: number; count: number }[];
  reconciliation_open: number;
  webhook_unprocessed: number;
  ledger: { cash: number; revenue: number; refunds: number };
  providers_available: string[];
}

interface OrderRow {
  id: number; reference: string; item_label: string; amount_minor: number;
  currency: string; provider: string; status: string; created_at: string;
}
interface RefundRow {
  id: number; reference: string; order_reference: string; amount_minor: number;
  currency: string; status: string; reason: string; created_at: string;
}

type Tab = 'overview' | 'transactions' | 'refunds';

export default function AdminFinance() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [tab, setTab] = useState<Tab>('overview');
  const [overview, setOverview] = useState<Overview | null>(null);
  const [orders, setOrders] = useState<OrderRow[]>([]);
  const [refunds, setRefunds] = useState<RefundRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [forbidden, setForbidden] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      if (tab === 'overview') {
        const res = await adminApi.finance.overview<Overview>();
        setOverview(res.data);
      } else if (tab === 'transactions') {
        const res = await adminApi.finance.transactions<{ results?: OrderRow[] } | OrderRow[]>();
        setOrders(Array.isArray(res.data) ? res.data : res.data.results ?? []);
      } else {
        const res = await adminApi.finance.refunds<{ results?: RefundRow[] } | RefundRow[]>();
        setRefunds(Array.isArray(res.data) ? res.data : res.data.results ?? []);
      }
    } catch (e: any) {
      if (e?.response?.status === 403) setForbidden(true);
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => { load(); }, [load]);

  const tabLabels: Record<Tab, string> = {
    overview: t('adminFinance.tabs.overview'),
    transactions: t('adminFinance.tabs.transactions'),
    refunds: t('adminFinance.tabs.refunds'),
  };

  const [pending, setPending] = useState<{ id: number; action: 'approve' | 'reject' } | null>(null);
  const [reason, setReason] = useState('');

  const handleRefund = async (id: number, action: 'approve' | 'reject', why: string) => {
    try {
      if (action === 'approve') await adminApi.finance.approveRefund(id, why);
      else await adminApi.finance.rejectRefund(id, why);
      toast.success(t('adminFinance.actionDone'));
      setPending(null);
      setReason('');
      load();
    } catch (e: any) {
      toast.error(e?.response?.data?.detail || t('adminFinance.actionFailed'));
    }
  };

  if (forbidden) {
    return (
      <div className="container mx-auto px-6 py-20 text-center">
        <AlertTriangle className="mx-auto h-10 w-10 text-warning" />
        <p className="mt-4 text-muted-foreground">{t('adminFinance.forbidden')}</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <SEO title={t('adminFinance.title')} description="" url="/admin/finance" />
      <div className="container mx-auto px-6 md:px-8 py-8">
        <h1 className="text-2xl font-bold text-foreground mb-1">{t('adminFinance.title')}</h1>
        <p className="text-sm text-muted-foreground mb-6">{t('adminFinance.subtitle')}</p>

        <div className="flex gap-2 mb-6 border-b border-border">
          {(['overview', 'transactions', 'refunds'] as Tab[]).map((tb) => (
            <button
              key={tb}
              onClick={() => setTab(tb)}
              className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors ${
                tab === tb ? 'border-primary text-foreground' : 'border-transparent text-muted-foreground hover:text-foreground'
              }`}
            >
              {tabLabels[tb]}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[...Array(4)].map((_, i) => <div key={i} className="h-24 rounded-2xl bg-muted animate-pulse" />)}
          </div>
        ) : tab === 'overview' && overview ? (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Metric icon={TrendingUp} label={t('adminFinance.gross')} value={formatMoney(overview.gross_minor, 'EGP', lang)} />
              <Metric icon={RefreshCcw} label={t('adminFinance.refunded')} value={formatMoney(overview.refunded_minor, 'EGP', lang)} />
              <Metric icon={DollarSign} label={t('adminFinance.net')} value={formatMoney(overview.net_minor, 'EGP', lang)} />
              <Metric icon={Receipt} label={t('adminFinance.ordersPaid')} value={<Bdi>{fmtNumber(overview.orders_paid, lang)}/{fmtNumber(overview.orders_total, lang)}</Bdi>} />
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <Panel title={t('adminFinance.ledger')}>
                <Row label={t('adminFinance.cash')} value={formatMoney(overview.ledger.cash, 'EGP', lang)} />
                <Row label={t('adminFinance.revenue')} value={formatMoney(overview.ledger.revenue, 'EGP', lang)} />
                <Row label={t('adminFinance.refunds')} value={formatMoney(overview.ledger.refunds, 'EGP', lang)} />
              </Panel>
              <Panel title={t('adminFinance.health')}>
                <Row label={t('adminFinance.refundsPending')} value={fmtNumber(overview.refunds_pending, lang)} />
                <Row label={t('adminFinance.reconOpen')} value={fmtNumber(overview.reconciliation_open, lang)} />
                <Row label={t('adminFinance.webhooksUnprocessed')} value={fmtNumber(overview.webhook_unprocessed, lang)} />
              </Panel>
              <Panel title={t('adminFinance.providers')}>
                {overview.providers_available.map((p) => (
                  <Row key={p} label={<Bdi>{p}</Bdi>} value={<Badge variant="secondary">{t('adminFinance.active')}</Badge>} />
                ))}
              </Panel>
            </div>

            <PaymentFunnelPanel />
          </div>
        ) : tab === 'transactions' ? (
          <Table
            head={[t('adminFinance.col.ref'), t('adminFinance.col.item'), t('adminFinance.col.amount'), t('adminFinance.col.provider'), t('adminFinance.col.status')]}
            rows={orders.map((o) => [<Bdi key="ref">{o.reference || `#${o.id}`}</Bdi>, <Bdi key="item">{o.item_label}</Bdi>, <Bdi key="amt">{formatMoney(o.amount_minor, o.currency, lang)}</Bdi>, <Bdi key="prov">{o.provider}</Bdi>, <StatusBadge key={o.id} status={o.status} />])}
            empty={t('adminFinance.empty')}
          />
        ) : (
          <div className="overflow-x-auto rounded-xl border border-border">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50 text-start">
                  {[t('adminFinance.col.ref'), t('adminFinance.col.order'), t('adminFinance.col.amount'), t('adminFinance.col.status'), t('adminFinance.col.actions')].map((h) => (
                    <th key={h} className="px-3 py-2 text-start font-semibold text-foreground">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {refunds.length === 0 ? (
                  <tr><td colSpan={5} className="px-3 py-8 text-center text-muted-foreground">{t('adminFinance.empty')}</td></tr>
                ) : refunds.map((r) => (
                  <tr key={r.id} className="border-t border-border/60">
                    <td className="px-3 py-2"><Bdi>{r.reference || `#${r.id}`}</Bdi></td>
                    <td className="px-3 py-2 text-muted-foreground"><Bdi>{r.order_reference}</Bdi></td>
                    <td className="px-3 py-2"><Bdi>{formatMoney(r.amount_minor, r.currency, lang)}</Bdi></td>
                    <td className="px-3 py-2"><StatusBadge status={r.status} /></td>
                    <td className="px-3 py-2">
                      {r.status === 'requested' && pending?.id === r.id ? (
                        <div className="flex flex-wrap items-center gap-1.5">
                          <input
                            type="text"
                            required
                            maxLength={500}
                            value={reason}
                            onChange={(e) => setReason(e.target.value)}
                            aria-label={t('adminFinance.reasonLabel')}
                            placeholder={t('adminFinance.reasonPlaceholder')}
                            className="h-7 rounded-md border border-border bg-background px-2 text-xs"
                          />
                          <Button size="sm" className="h-7" disabled={!reason.trim()} onClick={() => handleRefund(r.id, pending.action, reason.trim())}>
                            {t('adminFinance.reasonSubmit')}
                          </Button>
                          <Button size="sm" variant="ghost" className="h-7" onClick={() => { setPending(null); setReason(''); }}>
                            {t('adminFinance.reasonCancel')}
                          </Button>
                        </div>
                      ) : r.status === 'requested' ? (
                        <div className="flex gap-1.5">
                          <Button size="sm" variant="outline" className="h-7 gap-1" onClick={() => { setPending({ id: r.id, action: 'approve' }); setReason(''); }}>
                            <CheckCircle2 className="h-3.5 w-3.5 text-success" /> {t('adminFinance.approve')}
                          </Button>
                          <Button size="sm" variant="outline" className="h-7 gap-1" onClick={() => { setPending({ id: r.id, action: 'reject' }); setReason(''); }}>
                            <XCircle className="h-3.5 w-3.5 text-destructive" /> {t('adminFinance.reject')}
                          </Button>
                        </div>
                      ) : <span className="text-xs text-muted-foreground">—</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function Metric({ icon: Icon, label, value }: { icon: typeof DollarSign; label: string; value: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-border bg-card p-5">
      <div className="flex items-center gap-2 text-muted-foreground">
        <Icon className="h-4 w-4" aria-hidden="true" />
        <span className="text-xs font-medium uppercase tracking-wide">{label}</span>
      </div>
      <p className="mt-2 text-2xl font-bold text-foreground">{value}</p>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-border bg-card p-5">
      <h3 className="text-sm font-semibold text-foreground mb-3">{title}</h3>
      <div className="space-y-2">{children}</div>
    </div>
  );
}

function Row({ label, value }: { label: React.ReactNode; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium text-foreground">{value}</span>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const { t } = useTranslation();
  const labels: Record<string, string> = {
    paid: t('ar9Finance.status.paid'),
    completed: t('ar9Finance.status.completed'),
    failed: t('ar9Finance.status.failed'),
    rejected: t('ar9Finance.status.rejected'),
    refunded: t('ar9Finance.status.refunded'),
    partially_refunded: t('ar9Finance.status.partially_refunded'),
    requested: t('ar9Finance.status.requested'),
    pending: t('ar9Finance.status.pending'),
    approved: t('ar9Finance.status.approved'),
    cancelled: t('ar9Finance.status.cancelled'),
    created: t('ar9Finance.status.created'),
  };
  const tone =
    ['paid', 'completed'].includes(status) ? 'bg-success/10 text-success'
    : ['failed', 'rejected'].includes(status) ? 'bg-destructive/10 text-destructive'
    : ['refunded', 'partially_refunded'].includes(status) ? 'bg-warning/10 text-warning'
    : 'bg-muted text-muted-foreground';
  return <span className={`inline-block rounded-md px-2 py-0.5 text-xs font-medium ${tone}`}>{labels[status] ?? <Bdi>{status}</Bdi>}</span>;
}

function Table({ head, rows, empty }: { head: string[]; rows: React.ReactNode[][]; empty: string }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-muted/50">
            {head.map((h) => <th key={h} className="px-3 py-2 text-start font-semibold text-foreground">{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr><td colSpan={head.length} className="px-3 py-8 text-center text-muted-foreground">{empty}</td></tr>
          ) : rows.map((r, i) => (
            <tr key={i} className="border-t border-border/60">
              {r.map((c, j) => <td key={j} className="px-3 py-2">{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
