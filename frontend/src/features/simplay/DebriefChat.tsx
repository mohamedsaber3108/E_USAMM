import { useEffect, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { askCoach, getChat, type ChatHistory, type ChatMessage } from './debriefApi';

const MAX_MESSAGE = 500;

// Ask about your own run. Answers come from your log and name the step. Hidden while the switch is off (404).
export default function DebriefChat({ sessionId }: { sessionId: number }) {
  const { t } = useTranslation();
  const [info, setInfo] = useState<ChatHistory | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<'limit' | 'failed' | null>(null);

  useEffect(() => {
    let live = true;
    getChat(sessionId)
      .then((h) => {
        if (!live || !Array.isArray(h?.messages)) return;
        setInfo(h);
        setMessages(h.messages);
      })
      .catch(() => live && setInfo(null));
    return () => {
      live = false;
    };
  }, [sessionId]);

  if (!info) return null;
  const asked = messages.filter((m) => m.role === 'user').length;
  const full = asked >= info.max_messages;

  async function onSend(e: FormEvent) {
    e.preventDefault();
    if (!text.trim() || busy || full) return;
    setBusy(true);
    setError(null);
    try {
      const r = await askCoach(sessionId, text.trim());
      setMessages((m) => [...m, r.message, r.reply]);
      setText('');
    } catch (err) {
      const code = (err as { response?: { status?: number } })?.response?.status;
      setError(code === 429 ? 'limit' : 'failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="debrief-chat" data-testid="debrief-chat">
      <h2 id="debrief-chat" className="text-lg font-bold">{t('simPlayV2.chat.title')}</h2>
      <p>{t('simPlayV2.chat.help')}</p>
      <ul className="mt-2 space-y-2" aria-live="polite">
        {messages.map((m) => (
          <li key={m.id} className={m.role === 'user' ? 'font-bold' : ''}>
            <span className="sr-only">{t(m.role === 'user' ? 'simPlayV2.chat.you' : 'simPlayV2.chat.coach')}: </span>
            {m.text}
          </li>
        ))}
      </ul>
      <form onSubmit={onSend} className="mt-2">
        <label htmlFor="sim-chat-input" className="block text-sm">{t('simPlayV2.chat.label')}</label>
        <textarea id="sim-chat-input" className="mt-1 w-full rounded border p-2" rows={2}
          maxLength={MAX_MESSAGE} value={text} onChange={(e) => setText(e.target.value)} />
        <button type="submit" className="mt-2 rounded bg-primary px-4 py-2 text-primary-foreground"
          disabled={busy || full || !text.trim()}>
          {t('simPlayV2.chat.send')}
        </button>
        {full && <p role="status">{t('simPlayV2.chat.full')}</p>}
        {error && <p role="alert">{t(error === 'limit' ? 'simPlayV2.chat.limit' : 'simPlayV2.chat.error')}</p>}
      </form>
    </section>
  );
}
