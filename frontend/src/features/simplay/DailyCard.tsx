import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { getBoard, getDaily, type Board, type Daily } from './operateApi';

const slugOf = (id: string) => id.replace(/_/g, '-');
const pct = (n: number) => Math.round(n * 100);

// Daily Challenge: the same scenario and seed for everyone today. Hidden while the switch is off (404).
export default function DailyCard() {
  const { t } = useTranslation();
  const [daily, setDaily] = useState<Daily | null>(null);
  const [board, setBoard] = useState<Board | null>(null);
  const [boardFailed, setBoardFailed] = useState(false);

  useEffect(() => {
    let live = true;
    getDaily()
      .then((d) => live && setDaily(d && typeof d.seed === 'number' && d.scenario ? d : null))
      .catch(() => live && setDaily(null));
    return () => {
      live = false;
    };
  }, []);

  if (!daily) return null;

  const showBoard = () => {
    setBoardFailed(false);
    getBoard(daily).then(setBoard).catch(() => setBoardFailed(true));
  };

  return (
    <section aria-labelledby="sim-daily" className="mb-6 rounded-2xl border border-border/60 bg-card p-5"
      data-testid="daily-card">
      <h3 id="sim-daily" className="font-bold">{t('simPlayV2.daily.title')}</h3>
      <p className="text-sm text-muted-foreground">{t('simPlayV2.daily.help')}</p>
      <p className="mt-1 text-sm">
        {t('simPlayV2.daily.best')}: <bdi dir="ltr">{daily.best === null ? t('simPlayV2.daily.none') : `${pct(daily.best)}%`}</bdi>
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Link to={`/simulations/${slugOf(daily.scenario)}/play?seed=${daily.seed}&difficulty=${daily.difficulty}`}
          className="rounded bg-primary px-4 py-2 text-primary-foreground focus-ring">
          {t('simPlayV2.daily.play')}
        </Link>
        <button type="button" className="rounded border px-4 py-2" onClick={showBoard}>
          {t('simPlayV2.daily.board')}
        </button>
      </div>
      {boardFailed && <p role="alert" className="mt-2">{t('simPlayV2.daily.error')}</p>}
      {board && (
        board.rows.length === 0 ? (
          <p className="mt-2" role="status">{t('simPlayV2.daily.empty')}</p>
        ) : (
          <table className="mt-3 w-full text-start">
            <caption className="sr-only">{t('simPlayV2.daily.board')}</caption>
            <thead>
              <tr>
                <th scope="col" className="text-start">{t('simPlayV2.daily.rank')}</th>
                <th scope="col" className="text-start">{t('simPlayV2.daily.name')}</th>
                <th scope="col" className="text-start">{t('simPlayV2.daily.score')}</th>
              </tr>
            </thead>
            <tbody>
              {board.rows.map((r) => (
                <tr key={r.rank} className={r.is_self ? 'font-bold' : ''}>
                  <td><bdi dir="ltr">{r.rank}</bdi></td>
                  <td>{r.name}{r.is_self ? ` (${t('simPlayV2.daily.you')})` : ''}</td>
                  <td><bdi dir="ltr">{pct(r.composite)}%</bdi></td>
                </tr>
              ))}
            </tbody>
          </table>
        )
      )}
    </section>
  );
}
