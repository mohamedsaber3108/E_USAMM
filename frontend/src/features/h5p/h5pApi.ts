import client from '@/api/client';

// P27-08b: the signed address of one approved H5P package (P27-08a, GET /courses/<slug>/h5p/<id>/url/).
// The server answers 404 while H5P_EMBED_ENABLED is off, 403 when not enrolled, 402 without the cards.h5p feature.
export interface H5PAttribution {
  title: string;
  author: string;
  source: string;
  licence: string;
  licence_url: string;
}
export interface H5PSignedUrl {
  url: string;
  expires_at: number;
  attribution: H5PAttribution;
}

export const h5pApi = {
  signedUrl: (slug: string, id: number) =>
    client.get<H5PSignedUrl>(`/courses/${encodeURIComponent(slug)}/h5p/${id}/url/`),
};

/** Only the own-site content path may be played. Same shape check as the sealed player page. */
export const CONTENT_URL_RE = /^\/h5p-content\/[0-9a-f]{64}\/[0-9]+-[0-9]+-[0-9a-f]{64}\/$/;

export const playerSrc = (contentUrl: string): string => `/h5p-player/?src=${encodeURIComponent(contentUrl)}`;

/** A link from package data is shown only when it is plain http(s). */
export const safeHttpUrl = (u: string): string | null => {
  try {
    const p = new URL(u);
    return p.protocol === 'https:' || p.protocol === 'http:' ? p.href : null;
  } catch {
    return null;
  }
};
