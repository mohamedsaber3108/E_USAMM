import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, within, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import SkillTree, { layoutNodes } from './SkillTree';
import { Navbar } from '@/components/Navbar';
import { skillTreeApi, programsApi } from '@/api';

function translate(key: string, opts?: Record<string, unknown>) {
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
  return typeof v === 'string' ? v.replace('{{level}}', String(opts?.level ?? '')) : key;
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: 'en', changeLanguage: vi.fn() } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@xyflow/react', () => ({
  ReactFlow: ({ nodes }: { nodes: { id: string; data: { label: string } }[] }) => (
    <ul data-testid="flow">{nodes.map((n) => <li key={n.id}>{n.data.label}</li>)}</ul>
  ),
  Background: () => null,
  Controls: () => null,
}));
vi.mock('@xyflow/react/dist/style.css', () => ({}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { email: 'a@b.c' }, isAuthenticated: true, isLoading: false, logout: vi.fn() }),
}));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light', toggleTheme: vi.fn() }) }));
vi.mock('@/components/GlobalSearch', () => ({ default: () => null }));
vi.mock('@/components/CurrencySelector', () => ({ default: () => null }));
vi.mock('@/components/MasarIcon', () => ({ MasarIconCompact: () => null }));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return { ...actual, skillTreeApi: { get: vi.fn() }, programsApi: { list: vi.fn() } };
});

const get = skillTreeApi.get as unknown as ReturnType<typeof vi.fn>;
const plist = programsApi.list as unknown as ReturnType<typeof vi.fn>;

const data = {
  max_level: 4,
  nodes: [
    { id: 1, name_en: 'Variables', name_ar: '', domain: 'data', level: 3 },
    { id: 2, name_en: 'Loops', name_ar: '', domain: 'data', level: 0 },
  ],
  edges: [{ source: 1, target: 2, type: 'prerequisite' }],
};

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/skill-tree']}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('skill tree strings', () => {
  it('has the same skillTree keys in English and Arabic', () => {
    expect(Object.keys(ar.skillTree).sort()).toEqual(Object.keys(en.skillTree).sort());
  });
});

describe('layoutNodes', () => {
  it('puts a prerequisite target one column right of its source', () => {
    const pos = layoutNodes(data.nodes, data.edges);
    expect(pos.find((p) => p.id === 1)!.x).toBe(0);
    expect(pos.find((p) => p.id === 2)!.x).toBeGreaterThan(0);
  });
  it('survives a cycle', () => {
    const cyc = [...data.edges, { source: 2, target: 1, type: 'prerequisite' }];
    expect(layoutNodes(data.nodes, cyc)).toHaveLength(2);
  });
});

describe('SkillTree flag ON', () => {
  beforeEach(() => {
    get.mockReset();
    plist.mockReset();
    plist.mockRejectedValue({ response: { status: 404 } });
  });

  it('shows nodes with levels and the nav link', async () => {
    get.mockResolvedValue({ data });
    wrap(<><Navbar /><SkillTree /></>);
    const flow = await screen.findByTestId('flow');
    expect(within(flow).getByText('Variables (level 3)')).toBeInTheDocument();
    expect(within(flow).getByText('Loops (level 0)')).toBeInTheDocument();
    const link = await waitFor(() => within(screen.getByRole('menubar')).getByText('Skill tree'));
    expect(link.closest('a')).toHaveAttribute('href', '/skill-tree');
  });
});

describe('SkillTree flag OFF', () => {
  beforeEach(() => {
    get.mockReset();
    plist.mockReset();
    plist.mockRejectedValue({ response: { status: 404 } });
  });

  it('shows the unavailable notice and no nav link on 404', async () => {
    get.mockRejectedValue({ response: { status: 404 } });
    wrap(<><Navbar /><SkillTree /></>);
    expect(await screen.findByText('The skill tree is not open yet')).toBeInTheDocument();
    expect(within(screen.getByRole('menubar')).queryByText('Skill tree')).toBeNull();
  });
});
