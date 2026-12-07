import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ReactFlow, Background, Controls, type Edge, type Node } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import SEO from '@/components/SEO';
import { Skeleton } from '@/components/LoadingSpinner';
import { useSkillTree } from '@/hooks/useSkillTree';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import type { SkillTreeData, SkillTreeNode } from '@/api';

const LEVEL_BG = ['#f1f5f9', '#dbeafe', '#bfdbfe', '#93c5fd', '#3b82f6'];
const COL_W = 220;
const ROW_H = 90;

/** Put each node in a column by its longest prerequisite chain, and stack rows inside a column. */
export function layoutNodes(nodes: SkillTreeNode[], edges: SkillTreeData['edges']) {
  const ids = new Set(nodes.map((n) => n.id));
  const incoming = new Map<number, number[]>();
  for (const e of edges) {
    if (e.type !== 'prerequisite' || !ids.has(e.source) || !ids.has(e.target)) continue;
    incoming.set(e.target, [...(incoming.get(e.target) ?? []), e.source]);
  }
  const depth = new Map<number, number>();
  const visit = (id: number, seen: Set<number>): number => {
    if (depth.has(id)) return depth.get(id)!;
    if (seen.has(id)) return 0; // cycle: stop
    seen.add(id);
    const d = Math.max(-1, ...(incoming.get(id) ?? []).map((s) => visit(s, seen))) + 1;
    seen.delete(id);
    depth.set(id, d);
    return d;
  };
  const rows = new Map<number, number>();
  return nodes.map((n) => {
    const col = visit(n.id, new Set());
    const row = rows.get(col) ?? 0;
    rows.set(col, row + 1);
    return { id: n.id, x: col * COL_W, y: row * ROW_H };
  });
}

export default function SkillTree() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { data, isLoading, error } = useSkillTree();
  const [domain, setDomain] = useState('');

  const view = useMemo(() => {
    if (!data) return { nodes: [] as Node[], edges: [] as Edge[], domains: [] as string[] };
    const domains = [...new Set(data.nodes.map((n) => n.domain).filter((d): d is string => !!d))].sort();
    const list = domain ? data.nodes.filter((n) => n.domain === domain) : data.nodes;
    const pos = new Map(layoutNodes(list, data.edges).map((p) => [p.id, p]));
    const nodes: Node[] = list.map((n) => ({
      id: String(n.id),
      position: { x: pos.get(n.id)?.x ?? 0, y: pos.get(n.id)?.y ?? 0 },
      data: { label: `${isAr && n.name_ar ? n.name_ar : n.name_en} (${t('skillTree.level', { level: n.level })})` },
      style: { background: LEVEL_BG[Math.min(n.level, 4)], color: '#0f172a', border: '1px solid #64748b', borderRadius: 8, width: 180 },
    }));
    const keep = new Set(list.map((n) => n.id));
    const edges: Edge[] = data.edges
      .filter((e) => keep.has(e.source) && keep.has(e.target))
      .map((e) => ({
        id: `${e.source}-${e.target}-${e.type}`,
        source: String(e.source),
        target: String(e.target),
        animated: e.type === 'prerequisite',
      }));
    return { nodes, edges, domains };
  }, [data, domain, isAr, t]);

  if (httpStatus(error) === 404) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4" dir={isAr ? 'rtl' : 'ltr'}>
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('skillTree.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t('skillTree.unavailableBody')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-10 max-w-6xl" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('skillTree.title')} description={t('skillTree.subtitle')} url="/skill-tree" />
      <h1 className="text-3xl font-bold">{t('skillTree.title')}</h1>
      <p className="text-muted-foreground mt-2 mb-6">{t('skillTree.subtitle')}</p>

      {isLoading ? (
        <Skeleton className="h-96 w-full rounded-xl" />
      ) : error ? (
        <p role="alert" className="text-sm text-destructive">{t('skillTree.loadError')}</p>
      ) : view.nodes.length === 0 && !domain ? (
        <p className="text-muted-foreground">{t('skillTree.empty')}</p>
      ) : (
        <>
          <label className="flex items-center gap-2 mb-4 text-sm">
            <span>{t('skillTree.domain')}</span>
            <select
              className="border rounded-md px-2 py-1 bg-background"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
            >
              <option value="">{t('skillTree.allDomains')}</option>
              {view.domains.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </label>
          <div className="h-[560px] w-full rounded-xl border" dir="ltr">
            <ReactFlow nodes={view.nodes} edges={view.edges} nodesDraggable={false} nodesConnectable={false} fitView>
              <Background />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
        </>
      )}
    </div>
  );
}
