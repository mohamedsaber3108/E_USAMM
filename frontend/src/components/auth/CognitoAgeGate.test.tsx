import { useState } from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import en from '@/i18n/en.json';
import { AuthProvider, useAuth } from '@/contexts/AuthContext';
import AgeConfirmPrompt from './AgeConfirmPrompt';

const cognitoLoginApi = vi.fn();

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key.split('.').reduce((o: any, k) => o?.[k], en) ?? key,
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/api', () => ({
  authApi: {
    getUser: vi.fn().mockRejectedValue(new Error('anon')),
    cognitoLogin: (...a: unknown[]) => cognitoLoginApi(...a),
  },
}));

const ageError = { response: { status: 400, data: { code: 'age_confirmation_required' } } };

// Stand-in for a future Cognito login screen (none exists today).
function Harness() {
  const { cognitoLogin } = useAuth();
  const [need, setNeed] = useState(false);
  const [result, setResult] = useState('');
  const run = async (age: boolean) => {
    const r = await cognitoLogin('a@b.com', 'pw', age);
    setNeed(r === 'age_required');
    setResult(r);
  };
  return (
    <div>
      <button onClick={() => run(false)}>go</button>
      {need && <AgeConfirmPrompt onConfirm={() => run(true)} />}
      <span data-testid="result">{result}</span>
    </div>
  );
}

describe('Cognito login 18+ handling', () => {
  beforeEach(() => cognitoLoginApi.mockReset());

  it('shows the inline checkbox on age_confirmation_required, then resends with age_confirmed=true', async () => {
    cognitoLoginApi.mockRejectedValueOnce(ageError).mockResolvedValueOnce({ data: { detail: 'ok' } });
    render(<AuthProvider><Harness /></AuthProvider>);
    await act(async () => { fireEvent.click(screen.getByText('go')); });

    expect(await screen.findByRole('alert')).toHaveTextContent(en.legalConsent.mustBe18);
    expect(cognitoLoginApi).toHaveBeenLastCalledWith('a@b.com', 'pw', false);

    fireEvent.click(document.getElementById('cognito_age_confirmed')!);
    await waitFor(() => expect(cognitoLoginApi).toHaveBeenCalledTimes(2));
    expect(cognitoLoginApi).toHaveBeenLastCalledWith('a@b.com', 'pw', true);
    await waitFor(() => expect(screen.getByTestId('result')).toHaveTextContent('ok'));
  });

  it('rethrows other errors', async () => {
    cognitoLoginApi.mockRejectedValueOnce({ response: { status: 401, data: { detail: 'bad' } } });
    let caught: any;
    function Probe() {
      const { cognitoLogin } = useAuth();
      return <button onClick={() => cognitoLogin('a@b.com', 'x').catch((e) => { caught = e; })}>go</button>;
    }
    render(<AuthProvider><Probe /></AuthProvider>);
    await act(async () => { fireEvent.click(screen.getByText('go')); });
    expect(caught.response.status).toBe(401);
  });
});
