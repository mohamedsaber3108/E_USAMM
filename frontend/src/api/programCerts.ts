import client from './client';

// RQ-082 staff calls under /programs/admin/. Every call answers 404 while PROGRAMS_CERT_RULES_ENABLED is off.

export interface CertReasonLabel {
  code: string;
  en: string;
  ar: string;
}

export interface CertRule {
  cohort: number;
  min_attendance_percent: number;
  require_assignments: boolean;
  require_exam: boolean;
  require_approval: boolean;
}

export interface CertPreviewRow {
  user: number;
  email: string;
  eligible: boolean;
  reasons: string[];
  reason_labels: CertReasonLabel[];
}

export interface CertPreview {
  rule: CertRule;
  rows: CertPreviewRow[];
  eligible: number;
}

export interface CertApproveResult {
  issued: number[];
  skipped: { user: number; reason: string; reason_labels: CertReasonLabel[] }[];
}

export interface CertOverviewProgram {
  program: number;
  slug: string;
  title: string;
  enrolled: number;
  completed: number;
  issued: number;
  revoked: number;
  waiting: number;
}

export interface CertOverviewSponsor {
  sponsor: number;
  name: string;
  suppressed: boolean;
  min_group_size?: number;
  learners?: number;
  completed?: number;
  certificates?: number;
}

export interface CertOverview {
  programs: CertOverviewProgram[];
  sponsors: CertOverviewSponsor[];
}

export const programCertsApi = {
  rule: (cohort: number) => client.get<{ rule: CertRule | null }>(`/programs/admin/cohorts/${cohort}/certificate-rule/`),
  setRule: (cohort: number, body: Omit<CertRule, 'cohort'>) =>
    client.put<{ rule: CertRule }>(`/programs/admin/cohorts/${cohort}/certificate-rule/`, body),
  preview: (cohort: number) => client.get<CertPreview>(`/programs/admin/cohorts/${cohort}/certificates/preview/`),
  approve: (cohort: number, userIds: number[]) =>
    client.post<CertApproveResult>(`/programs/admin/cohorts/${cohort}/certificates/approve/`, { user_ids: userIds }),
  overview: () => client.get<CertOverview>('/programs/admin/certificates/overview/'),
};

/** The API sends detail_en and detail_ar on its own errors. */
export function certErrorText(e: unknown, isAr: boolean, fallback: string): string {
  const d = (e as { response?: { data?: { detail?: string; detail_en?: string; detail_ar?: string } } })?.response?.data;
  return (isAr ? d?.detail_ar : d?.detail_en) || d?.detail || fallback;
}
