import { describe, it, expect, afterAll } from 'vitest';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { parseMissingKeyHandler } from './index';

const script = path.resolve(__dirname, '../../scripts/admin-i18n-gate.mjs');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'admin-gate-'));
afterAll(() => fs.rmSync(tmp, { recursive: true, force: true }));

function run(env: Record<string, string>) {
  return spawnSync(process.execPath, [script], { env: { ...process.env, ...env }, encoding: 'utf8' });
}

function fixture(name: string, page: string) {
  const src = path.join(tmp, name, 'src');
  fs.mkdirSync(path.join(src, 'i18n'), { recursive: true });
  fs.mkdirSync(path.join(src, 'pages'), { recursive: true });
  fs.writeFileSync(path.join(src, 'i18n', 'en.json'), JSON.stringify({ admin: { ok: 'Ok' } }));
  fs.writeFileSync(path.join(src, 'i18n', 'ar.json'), JSON.stringify({ admin: { ok: 'حسنا' } }));
  fs.writeFileSync(path.join(src, 'pages', 'AdminDemo.tsx'), page);
  return {
    ADMIN_GATE_SRC: src,
    ADMIN_GATE_BASELINE: path.join(tmp, name, 'baseline.json'),
    ADMIN_GATE_OUT: path.join(tmp, name, 'adminGate.report.json'),
  };
}

describe('admin i18n gate script', () => {
  it('report mode exits 0 on existing debt and writes the report', () => {
    const env = fixture('report', "export const A = () => t('admin.missing');");
    expect(run({ ...env, ADMIN_GATE_WRITE_BASELINE: '1' }).status).toBe(0);
    const r = run({ ...env, ADMIN_I18N_GATE: 'report' });
    expect(r.status).toBe(0);
    const report = JSON.parse(fs.readFileSync(env.ADMIN_GATE_OUT, 'utf8'));
    expect(report.files['pages/AdminDemo.tsx'].G1).toBe(1);
    expect(report.mode).toBe('report');
  });

  it('fail mode exits 1 on a planted missing key', () => {
    const env = fixture('fail', "export const A = () => t('admin.planted');");
    run({ ...env, ADMIN_GATE_WRITE_BASELINE: '1' });
    expect(run({ ...env, ADMIN_I18N_GATE: 'fail' }).status).toBe(1);
  });

  it('fail mode exits 0 when there is no debt', () => {
    const env = fixture('clean', "export const A = () => t('admin.ok');");
    expect(run({ ...env, ADMIN_I18N_GATE: 'fail' }).status).toBe(0);
  });

  it('exits 1 in report mode when a count goes up against the baseline', () => {
    const env = fixture('up', "export const A = () => t('admin.ok');");
    run({ ...env, ADMIN_GATE_WRITE_BASELINE: '1' });
    fs.writeFileSync(
      path.join(path.dirname(env.ADMIN_GATE_BASELINE), 'src', 'pages', 'AdminDemo.tsx'),
      "export const A = () => t('admin.newMissing');",
    );
    const r = run({ ...env, ADMIN_I18N_GATE: 'report' });
    expect(r.status).toBe(1);
    expect(r.stderr).toContain('NEW DEBT');
  });

  function side(name: string, enJson: object, arJson?: object) {
    const env = fixture(name, "export const A = () => t('admin.ok');");
    const dir = path.join(path.dirname(env.ADMIN_GATE_BASELINE), 'src', 'i18n', 'modules');
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, 'demo.en.json'), JSON.stringify(enJson));
    if (arJson) fs.writeFileSync(path.join(dir, 'demo.ar.json'), JSON.stringify(arJson));
    return env;
  }

  it('side files: a key with Arabic passes', () => {
    const env = side('side-ok', { demoHelp: { a: 'A' } }, { demoHelp: { a: 'ألف' } });
    const r = run({ ...env, ADMIN_I18N_GATE: 'report' });
    expect(r.status).toBe(0);
    expect(JSON.parse(fs.readFileSync(env.ADMIN_GATE_OUT, 'utf8')).totals.G7).toBe(0);
  });

  it('side files: a key missing Arabic is counted and fails', () => {
    const env = side('side-missing', { demoHelp: { a: 'A', b: 'B' } }, { demoHelp: { a: 'ألف' } });
    const r = run({ ...env, ADMIN_I18N_GATE: 'report' });
    expect(r.status).toBe(1);
    expect(r.stderr).toContain('demo: demoHelp.b has no Arabic');
    expect(JSON.parse(fs.readFileSync(env.ADMIN_GATE_OUT, 'utf8')).totals.G7).toBe(1);
  });

  it('side files: an English copy in the Arabic file, or no ar file, is counted', () => {
    expect(run({ ...side('side-copy', { k: { a: 'Same' } }, { k: { a: 'Same' } }), ADMIN_I18N_GATE: 'report' }).status).toBe(1);
    expect(run({ ...side('side-noar', { k: { a: 'A' } }), ADMIN_I18N_GATE: 'report' }).stderr).toContain('missing ar side file');
  });

  it('the repo itself passes against the committed baseline in report mode', () => {
    const out = path.join(tmp, 'repo.report.json');
    const r = run({ ADMIN_GATE_OUT: out, ADMIN_I18N_GATE: 'report' });
    expect(r.status).toBe(0);
    expect(JSON.parse(fs.readFileSync(out, 'utf8')).fileCount).toBeGreaterThan(30);
  });
});

describe('parseMissingKeyHandler', () => {
  it('never returns the raw key', () => {
    expect(parseMissingKeyHandler('admin.users.someTitle')).toBe('some Title');
    expect(parseMissingKeyHandler('admin.users.x', 'Default text')).toBe('Default text');
  });
});
