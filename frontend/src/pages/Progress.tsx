import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from 'chart.js';
import type { ChartOptions } from 'chart.js';
import { Bar, Line } from 'react-chartjs-2';
import { ApiError, api } from '../api/client';
import type { Mood, ProgressCharts, ProgressSummary } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Tooltip, Legend, Filler);

function moodKey(mood: Mood): TranslationKey {
  return `mood_${mood}` as TranslationKey;
}

function shortDate(iso: string): string {
  return iso.length >= 10 ? iso.slice(5, 10) : iso;
}

const baseOptions: ChartOptions<'line'> = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 8 } },
    y: { beginAtZero: true, grid: { color: 'rgba(148, 163, 184, 0.2)' } },
  },
};

const barOptions: ChartOptions<'bar'> = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 7 } },
    y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: 'rgba(148, 163, 184, 0.2)' } },
  },
};

export default function Progress() {
  const { t } = useI18n();
  const [summary, setSummary] = useState<ProgressSummary | null>(null);
  const [charts, setCharts] = useState<ProgressCharts | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [summaryData, chartsData] = await Promise.all([api.progressSummary(), api.progressCharts()]);
      setSummary(summaryData);
      setCharts(chartsData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('progressLoadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !summary) {
    return (
      <div className="space-y-4">
        <PageHeading title={t('progressTitle')} subtitle={t('progressSubtitle')} />
        <LoadingBlock label={t('loading')} />
      </div>
    );
  }

  if (error && !summary) {
    return (
      <div className="space-y-4">
        <PageHeading title={t('progressTitle')} subtitle={t('progressSubtitle')} />
        <ErrorNotice message={error} onRetry={() => void load()} retryLabel={t('tryAgain')} />
      </div>
    );
  }

  if (!summary || !charts) return null;

  const cards: { label: string; value: string; icon: string }[] = [
    { label: t('progressStreak'), value: t('streakDays', { count: summary.streak.current }), icon: '🔥' },
    { label: t('progressLongest'), value: t('streakDays', { count: summary.streak.longest }), icon: '🏅' },
    { label: t('progressPoints'), value: String(summary.total_points), icon: '⭐' },
    {
      label: t('progressCompleted'),
      value: `${summary.challenges_completed} / ${summary.total_challenges}`,
      icon: '✅',
    },
    { label: t('progressLevel'), value: `${summary.current_level} / 5`, icon: '🪜' },
    {
      label: t('progressFearDrop'),
      value: summary.average_fear_drop === null ? '–' : `${summary.average_fear_drop}`,
      icon: '📉',
    },
    {
      label: t('progressMoodToday'),
      value: summary.mood_today ? t(moodKey(summary.mood_today)) : '–',
      icon: '🙂',
    },
  ];

  const confidenceLabels = charts.confidence.map((point) => shortDate(point.date));
  const confidenceData = {
    labels: confidenceLabels,
    datasets: [
      {
        label: t('progressConfidenceChart'),
        data: charts.confidence.map((point) => point.total),
        borderColor: 'rgb(56, 108, 184)',
        backgroundColor: 'rgba(76, 134, 209, 0.18)',
        fill: true,
        tension: 0.35,
        pointRadius: 4,
      },
    ],
  };

  const moodLabels = charts.mood.map((point) => shortDate(point.date));
  const moodData = {
    labels: moodLabels,
    datasets: [
      {
        label: t('progressMoodChart'),
        data: charts.mood.map((point) => point.value),
        borderColor: 'rgb(67, 144, 102)',
        backgroundColor: 'rgba(99, 174, 132, 0.2)',
        fill: true,
        tension: 0.35,
        pointRadius: 4,
      },
    ],
  };
  const moodOptions: ChartOptions<'line'> = {
    ...baseOptions,
    scales: {
      ...baseOptions.scales,
      y: { beginAtZero: true, min: 0, max: 5, ticks: { stepSize: 1 }, grid: { color: 'rgba(148, 163, 184, 0.2)' } },
    },
  };

  const activityData = {
    labels: charts.activity.map((point) => shortDate(point.date)),
    datasets: [
      {
        label: t('progressActivityChart'),
        data: charts.activity.map((point) => point.completed),
        backgroundColor: 'rgba(144, 117, 205, 0.75)',
        borderRadius: 6,
        maxBarThickness: 28,
      },
    ],
  };

  const hasConfidence = charts.confidence.length > 0;
  const hasMood = charts.mood.length > 0;
  const hasActivity = charts.completed_total > 0;

  return (
    <div className="space-y-5">
      <PageHeading title={t('progressTitle')} subtitle={t('progressSubtitle')} />
      {error && <ErrorNotice message={error} />}

      {summary.quiz_due && (
        <section className="card border-2 border-lavender-200 bg-lavender-50" aria-labelledby="progress-quiz-title">
          <h2 id="progress-quiz-title" className="text-lg font-bold text-lavender-900">
            {t('progressQuizDueTitle')}
          </h2>
          <p className="mt-1 text-sm text-lavender-900">{t('progressQuizDueText')}</p>
          <Link to="/quiz?retake=1" className="btn-lavender mt-3">
            {t('retakeQuiz')}
          </Link>
        </section>
      )}

      <section aria-label={t('progressTitle')} className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {cards.map((card) => (
          <div key={card.label} className="card p-4">
            <span aria-hidden="true" className="text-2xl">
              {card.icon}
            </span>
            <p className="mt-1 text-xs font-semibold uppercase tracking-wide text-slate-500">{card.label}</p>
            <p className="text-xl font-bold text-calm-900">{card.value}</p>
          </div>
        ))}
      </section>

      <section className="card bg-gradient-to-br from-white to-sage-50" aria-labelledby="insight-title">
        <h2 id="insight-title" className="text-lg font-bold text-calm-900">
          {t('progressInsightTitle')}
        </h2>
        <p className="mt-2 text-base leading-relaxed text-slate-700">
          {t('progressInsight', {
            done: summary.challenges_completed,
            total: summary.total_challenges,
            streak: t('streakDays', { count: summary.streak.current }),
          })}
        </p>
        {summary.average_fear_drop !== null && (
          <p className="mt-2 text-base leading-relaxed text-sage-900">
            {t('progressInsightFear', { drop: summary.average_fear_drop })}
          </p>
        )}
        {summary.confidence_gain !== null && summary.confidence_gain > 0 && (
          <p className="mt-2 text-base leading-relaxed text-lavender-900">
            {t('progressConfidenceChart')}: +{summary.confidence_gain}
          </p>
        )}
        {hasMood && <p className="mt-2 text-sm text-slate-600">{t('progressInsightMood')}</p>}
      </section>

      <section className="card" aria-labelledby="confidence-chart-title">
        <h2 id="confidence-chart-title" className="text-lg font-bold text-calm-900">
          {t('progressConfidenceChart')}
        </h2>
        {hasConfidence ? (
          <>
            <div className="mt-3 h-64">
              <Line
                data={confidenceData}
                options={{
                  ...baseOptions,
                  scales: {
                    ...baseOptions.scales,
                    y: { beginAtZero: true, min: 0, max: 25, ticks: { stepSize: 5 }, grid: { color: 'rgba(148, 163, 184, 0.2)' } },
                  },
                }}
                role="img"
                aria-label={t('progressConfidenceChart')}
              />
            </div>
            <ul className="sr-only">
              {charts.confidence.map((point) => (
                <li key={`confidence-${point.date}`}>
                  {point.date}: {point.total} {t('chartScore')}
                </li>
              ))}
            </ul>
          </>
        ) : (
          <p className="mt-2 text-sm text-slate-600">{t('progressChartEmpty')}</p>
        )}
      </section>

      <section className="card" aria-labelledby="mood-chart-title">
        <h2 id="mood-chart-title" className="text-lg font-bold text-calm-900">
          {t('progressMoodChart')}
        </h2>
        {hasMood ? (
          <>
            <div className="mt-3 h-64">
              <Line data={moodData} options={moodOptions} role="img" aria-label={t('progressMoodChart')} />
            </div>
            <ul className="sr-only">
              {charts.mood.map((point) => (
                <li key={`mood-${point.date}`}>
                  {point.date}: {t(moodKey(point.mood))} ({point.value}/5)
                </li>
              ))}
            </ul>
          </>
        ) : (
          <p className="mt-2 text-sm text-slate-600">{t('progressChartEmpty')}</p>
        )}
      </section>

      <section className="card" aria-labelledby="activity-chart-title">
        <h2 id="activity-chart-title" className="text-lg font-bold text-calm-900">
          {t('progressActivityChart')}
        </h2>
        {hasActivity ? (
          <>
            <div className="mt-3 h-64">
              <Bar data={activityData} options={barOptions} role="img" aria-label={t('progressActivityChart')} />
            </div>
            <ul className="sr-only">
              {charts.activity
                .filter((point) => point.completed > 0)
                .map((point) => (
                  <li key={`activity-${point.date}`}>
                    {point.date}: {point.completed}
                  </li>
                ))}
            </ul>
          </>
        ) : (
          <p className="mt-2 text-sm text-slate-600">{t('progressChartEmpty')}</p>
        )}
      </section>

      <section className="card" aria-labelledby="fear-list-title">
        <h2 id="fear-list-title" className="text-lg font-bold text-calm-900">
          {t('progressFearTitle')}
        </h2>
        {charts.fear.length === 0 ? (
          <p className="mt-2 text-sm text-slate-600">{t('progressChartEmpty')}</p>
        ) : (
          <ul className="mt-3 space-y-2">
            {charts.fear.slice(-8).map((point, index) => (
              <li
                key={`fear-${point.date}-${index}`}
                className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-calm-50 px-4 py-2 text-sm"
              >
                <span className="font-medium text-slate-800">{point.title}</span>
                <span className="font-semibold text-calm-800">
                  {t('chartBefore')}: {point.before} → {t('chartAfter')}: {point.after}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
