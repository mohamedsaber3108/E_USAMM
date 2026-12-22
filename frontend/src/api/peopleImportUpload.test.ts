import { describe, it, expect, vi, afterEach } from 'vitest';
import type { InternalAxiosRequestConfig } from 'axios';
import client from './client';
import { adminApi } from './admin';

vi.mock('../i18n', () => ({ default: { language: 'en' } }));

describe('people import upload', () => {
  const original = client.defaults.adapter;
  afterEach(() => {
    client.defaults.adapter = original;
  });

  it('sends the file as multipart form data, not JSON', async () => {
    let seen: InternalAxiosRequestConfig | undefined;
    client.defaults.adapter = async (config) => {
      seen = config;
      return { data: { id: 1 }, status: 200, statusText: 'OK', headers: {}, config };
    };
    const file = new File(['first_name,last_name,email\nSara,Ahmed,sara@example.com\n'], 'users.csv', {
      type: 'text/csv',
    });
    await adminApi.peopleImport.createBatch({ file });
    expect(seen?.data).toBeInstanceOf(FormData);
    expect((seen?.data as FormData).get('file')).toBeInstanceOf(File);
  });

  it('still sends pasted text as JSON', async () => {
    let seen: InternalAxiosRequestConfig | undefined;
    client.defaults.adapter = async (config) => {
      seen = config;
      return { data: { id: 1 }, status: 200, statusText: 'OK', headers: {}, config };
    };
    await adminApi.peopleImport.createBatch({ text: 'sara@example.com' });
    expect(typeof seen?.data).toBe('string');
    expect(JSON.parse(seen?.data as string)).toEqual({ text: 'sara@example.com' });
  });
});
