import { useEffect, useRef, useState } from 'react';
import type { PointerEvent as ReactPointerEvent } from 'react';
import { PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const BUBBLE_COUNT = 8;
const BUBBLE_COLORS = [
  'from-calm-200 to-calm-300',
  'from-lavender-200 to-lavender-300',
  'from-sage-200 to-sage-300',
];

interface Bubble {
  id: number;
  left: number;
  top: number;
  size: number;
  color: string;
  delay: number;
}

function randomBubble(id: number): Bubble {
  return {
    id,
    left: 4 + Math.random() * 76,
    top: 6 + Math.random() * 66,
    size: 46 + Math.round(Math.random() * 26),
    color: BUBBLE_COLORS[id % BUBBLE_COLORS.length],
    delay: Math.random() * 2.5,
  };
}

function BubbleGame() {
  const { t } = useI18n();
  const [bubbles, setBubbles] = useState<Bubble[]>(() =>
    Array.from({ length: BUBBLE_COUNT }, (_, index) => randomBubble(index))
  );
  const [popped, setPopped] = useState(0);
  const timers = useRef<number[]>([]);

  useEffect(
    () => () => {
      timers.current.forEach((id) => window.clearTimeout(id));
    },
    []
  );

  const pop = (id: number) => {
    setPopped((value) => value + 1);
    setBubbles((prev) => prev.map((bubble) => (bubble.id === id ? { ...bubble, size: 0 } : bubble)));
    const timer = window.setTimeout(() => {
      setBubbles((prev) => prev.map((bubble) => (bubble.id === id ? randomBubble(id) : bubble)));
    }, 350);
    timers.current.push(timer);
  };

  const reset = () => {
    setPopped(0);
    setBubbles(Array.from({ length: BUBBLE_COUNT }, (_, index) => randomBubble(index)));
  };

  return (
    <section className="card" aria-labelledby="bubbles-title">
      <h2 id="bubbles-title" className="text-xl font-bold text-calm-900">
        {t('gamesBubblesTitle')}
      </h2>
      <p className="mt-1 text-sm text-slate-600">{t('gamesBubblesText')}</p>
      <div className="relative mt-3 h-72 overflow-hidden rounded-3xl bg-gradient-to-b from-calm-100 to-white ring-1 ring-calm-100">
        {bubbles.map((bubble) => (
          <button
            key={bubble.id}
            type="button"
            aria-label={t('gamesBubbleLabel')}
            onClick={() => pop(bubble.id)}
            className={`bubble-float absolute rounded-full bg-gradient-to-br ${bubble.color} shadow-soft transition-all duration-300`}
            style={{
              left: `${bubble.left}%`,
              top: `${bubble.top}%`,
              width: bubble.size,
              height: bubble.size,
              animationDelay: `${bubble.delay}s`,
            }}
          />
        ))}
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-semibold text-calm-800" aria-live="polite">
          {t('gamesBubblesPopped', { count: popped })}
        </p>
        <button type="button" className="btn-secondary text-sm" onClick={reset}>
          {t('gamesBubblesReset')}
        </button>
      </div>
    </section>
  );
}

// Soft colours shared by the paint game and the colour game.
const SOFT_COLORS: { key: TranslationKey; value: string }[] = [
  { key: 'gamesColourBlue', value: '#93c5fd' },
  { key: 'gamesColourLavender', value: '#c4b5fd' },
  { key: 'gamesColourMint', value: '#86efac' },
  { key: 'gamesColourYellow', value: '#fde68a' },
];

function PaintSkyGame() {
  const { t } = useI18n();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const drawing = useRef(false);
  const lastPoint = useRef<{ x: number; y: number } | null>(null);
  const [colorIndex, setColorIndex] = useState(0);

  const getPoint = (event: ReactPointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return { x: 0, y: 0 };
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((event.clientX - rect.left) / rect.width) * canvas.width,
      y: ((event.clientY - rect.top) / rect.height) * canvas.height,
    };
  };

  const drawStroke = (event: ReactPointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    if (!canvas || !ctx) return;
    const point = getPoint(event);
    const from = lastPoint.current ?? point;
    ctx.strokeStyle = SOFT_COLORS[colorIndex].value;
    ctx.lineWidth = 28;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha = 0.55;
    ctx.beginPath();
    ctx.moveTo(from.x, from.y);
    ctx.lineTo(point.x, point.y);
    ctx.stroke();
    lastPoint.current = point;
  };

  const clear = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    if (!canvas || !ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    lastPoint.current = null;
  };

  return (
    <section className="card" aria-labelledby="paint-title">
      <h2 id="paint-title" className="text-xl font-bold text-calm-900">
        {t('gamesPaintTitle')}
      </h2>
      <p className="mt-1 text-sm text-slate-600">{t('gamesPaintText')}</p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {SOFT_COLORS.map((colour, index) => (
          <button
            key={colour.key}
            type="button"
            aria-label={t(colour.key)}
            aria-pressed={colorIndex === index}
            onClick={() => setColorIndex(index)}
            className={`h-10 w-10 rounded-full ring-2 transition ${
              colorIndex === index ? 'scale-110 ring-calm-700' : 'ring-white'
            }`}
            style={{ backgroundColor: colour.value }}
          />
        ))}
      </div>
      <div className="relative mt-3 h-72 overflow-hidden rounded-3xl bg-gradient-to-b from-calm-100 to-lavender-50 ring-1 ring-calm-100">
        <canvas
          ref={canvasRef}
          width={600}
          height={288}
          aria-label={t('gamesPaintCanvasLabel')}
          className="absolute inset-0 h-full w-full touch-none cursor-crosshair"
          onPointerDown={(event) => {
            event.currentTarget.setPointerCapture(event.pointerId);
            drawing.current = true;
            lastPoint.current = null;
            drawStroke(event);
          }}
          onPointerMove={(event) => {
            if (drawing.current) drawStroke(event);
          }}
          onPointerUp={() => {
            drawing.current = false;
            lastPoint.current = null;
          }}
          onPointerCancel={() => {
            drawing.current = false;
            lastPoint.current = null;
          }}
        />
      </div>
      <div className="mt-3 flex justify-end">
        <button type="button" className="btn-secondary text-sm" onClick={clear}>
          {t('gamesPaintClear')}
        </button>
      </div>
    </section>
  );
}

interface Stone {
  id: number;
  x: number;
  layer: number;
  width: number;
  color: string;
}

const STONE_COLORS = ['#d6d3d1', '#cbd5e1', '#e7e5e4', '#fecdd3'];
const MAX_STONES = 12;

function StoneStackGame() {
  const { t } = useI18n();
  const [stones, setStones] = useState<Stone[]>([]);
  const nextId = useRef(1);

  const addStone = (x: number) => {
    setStones((prev) => {
      if (prev.length >= MAX_STONES) return prev;
      const near = prev.filter((stone) => Math.abs(stone.x - x) < 14);
      const stone: Stone = {
        id: nextId.current++,
        x: Math.min(90, Math.max(10, x)),
        layer: near.length,
        width: 58 + Math.round(Math.random() * 26),
        color: STONE_COLORS[prev.length % STONE_COLORS.length],
      };
      return [...prev, stone];
    });
  };

  const full = stones.length >= MAX_STONES;

  return (
    <section className="card" aria-labelledby="stones-title">
      <h2 id="stones-title" className="text-xl font-bold text-calm-900">
        {t('gamesStonesTitle')}
      </h2>
      <p className="mt-1 text-sm text-slate-600">{t('gamesStonesText')}</p>
      <button
        type="button"
        aria-label={t('gamesStonesAreaLabel')}
        onClick={(event) => {
          const rect = event.currentTarget.getBoundingClientRect();
          addStone(((event.clientX - rect.left) / rect.width) * 100);
        }}
        className="relative mt-3 block h-72 w-full cursor-pointer overflow-hidden rounded-3xl bg-gradient-to-b from-calm-100 to-lavender-100 ring-1 ring-calm-100"
      >
        {stones.map((stone) => (
          <span
            key={stone.id}
            aria-hidden="true"
            className="pointer-events-none absolute block h-6 -translate-x-1/2 rounded-full shadow-soft ring-1 ring-white/70 transition-all duration-300"
            style={{
              left: `${stone.x}%`,
              bottom: 16 + stone.layer * 26,
              width: stone.width,
              backgroundColor: stone.color,
            }}
          />
        ))}
      </button>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <div className="text-sm font-semibold text-calm-800" aria-live="polite">
          <p>{t('gamesStonesCount', { count: stones.length })}</p>
          {full && <p className="mt-1 text-sage-800">{t('gamesStonesFull')}</p>}
        </div>
        <button type="button" className="btn-secondary text-sm" onClick={() => setStones([])}>
          {t('gamesStonesReset')}
        </button>
      </div>
    </section>
  );
}

const PATTERN_COUNT = 16;

function ColourPatternGame() {
  const { t } = useI18n();
  const [colorIndex, setColorIndex] = useState(0);
  const [cells, setCells] = useState<(number | null)[]>(() => Array.from({ length: PATTERN_COUNT }, () => null));

  const filled = cells.filter((cell) => cell !== null).length;
  const done = filled === PATTERN_COUNT;

  return (
    <section className="card" aria-labelledby="pattern-title">
      <h2 id="pattern-title" className="text-xl font-bold text-calm-900">
        {t('gamesPatternTitle')}
      </h2>
      <p className="mt-1 text-sm text-slate-600">{t('gamesPatternText')}</p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {SOFT_COLORS.map((colour, index) => (
          <button
            key={colour.key}
            type="button"
            aria-label={t(colour.key)}
            aria-pressed={colorIndex === index}
            onClick={() => setColorIndex(index)}
            className={`h-10 w-10 rounded-full ring-2 transition ${
              colorIndex === index ? 'scale-110 ring-calm-700' : 'ring-white'
            }`}
            style={{ backgroundColor: colour.value }}
          />
        ))}
      </div>
      <div className="mt-3 grid grid-cols-4 gap-2 rounded-3xl bg-calm-50 p-3 ring-1 ring-calm-100">
        {cells.map((cell, index) => (
          <button
            key={index}
            type="button"
            aria-label={t('gamesPatternCellLabel', { index: index + 1 })}
            aria-pressed={cell !== null}
            onClick={() =>
              setCells((prev) => prev.map((value, i) => (i === index ? colorIndex : value)))
            }
            className="grid aspect-square place-items-center rounded-full ring-1 ring-calm-100 transition hover:scale-105"
            style={{ backgroundColor: cell === null ? '#ffffff' : SOFT_COLORS[cell].value }}
          >
            <span aria-hidden="true" className={cell === null ? 'text-calm-300' : 'opacity-0'}>
              ○
            </span>
          </button>
        ))}
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <div className="text-sm font-semibold text-calm-800" aria-live="polite">
          <p>{t('gamesPatternFilled', { count: filled })}</p>
          {done && <p className="mt-1 text-sage-800">{t('gamesPatternDone')}</p>}
        </div>
        <button
          type="button"
          className="btn-secondary text-sm"
          onClick={() => setCells(Array.from({ length: PATTERN_COUNT }, () => null))}
        >
          {t('gamesPatternReset')}
        </button>
      </div>
    </section>
  );
}

const SYMBOLS = ['🌿', '🌙', '🫧', '🌸', '☀️', '🍃'];

interface MemoryCard {
  id: number;
  symbol: string;
}

function shuffledCards(): MemoryCard[] {
  const cards: MemoryCard[] = SYMBOLS.flatMap((symbol, index) => [
    { id: index * 2, symbol },
    { id: index * 2 + 1, symbol },
  ]);
  for (let index = cards.length - 1; index > 0; index -= 1) {
    const swap = Math.floor(Math.random() * (index + 1));
    [cards[index], cards[swap]] = [cards[swap], cards[index]];
  }
  return cards;
}

function MemoryGame() {
  const { t } = useI18n();
  const [cards, setCards] = useState<MemoryCard[]>(shuffledCards);
  const [flipped, setFlipped] = useState<number[]>([]);
  const [matched, setMatched] = useState<string[]>([]);
  const [moves, setMoves] = useState(0);

  useEffect(() => {
    if (flipped.length !== 2) return;
    const first = cards.find((card) => card.id === flipped[0]);
    const second = cards.find((card) => card.id === flipped[1]);
    if (!first || !second) return;
    const isMatch = first.symbol === second.symbol;
    const timer = window.setTimeout(
      () => {
        if (isMatch) setMatched((prev) => [...prev, first.symbol]);
        setFlipped([]);
      },
      isMatch ? 450 : 800
    );
    return () => window.clearTimeout(timer);
  }, [flipped, cards]);

  const flip = (card: MemoryCard) => {
    if (flipped.length === 2 || flipped.includes(card.id) || matched.includes(card.symbol)) return;
    if (flipped.length === 1) setMoves((value) => value + 1);
    setFlipped((prev) => [...prev, card.id]);
  };

  const reset = () => {
    setCards(shuffledCards());
    setFlipped([]);
    setMatched([]);
    setMoves(0);
  };

  const won = matched.length === SYMBOLS.length;

  return (
    <section className="card" aria-labelledby="memory-title">
      <h2 id="memory-title" className="text-xl font-bold text-calm-900">
        {t('gamesMemoryTitle')}
      </h2>
      <p className="mt-1 text-sm text-slate-600">{t('gamesMemoryText')}</p>
      <div className="mt-3 grid grid-cols-4 gap-2">
        {cards.map((card, index) => {
          const open = flipped.includes(card.id) || matched.includes(card.symbol);
          return (
            <button
              key={card.id}
              type="button"
              aria-label={open ? card.symbol : t('gamesCardLabel', { index: index + 1 })}
              aria-pressed={open}
              onClick={() => flip(card)}
              className={`grid aspect-square place-items-center rounded-2xl text-2xl ring-1 transition ${
                open ? 'bg-sage-50 ring-sage-300' : 'bg-calm-100 text-transparent ring-calm-200 hover:bg-calm-200'
              }`}
            >
              <span aria-hidden="true">{open ? card.symbol : '❔'}</span>
            </button>
          );
        })}
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <div className="text-sm font-semibold text-calm-800" aria-live="polite">
          <p>{t('gamesMemoryMoves', { count: moves })}</p>
          <p>{t('gamesMemoryPairs', { found: matched.length, total: SYMBOLS.length })}</p>
        </div>
        <button type="button" className="btn-secondary text-sm" onClick={reset}>
          {t('gamesMemoryReset')}
        </button>
      </div>
      {won && (
        <p role="status" className="mt-3 rounded-2xl bg-sage-50 px-4 py-2 text-sm font-semibold text-sage-800">
          {t('gamesMemoryWon')}
        </p>
      )}
    </section>
  );
}

export default function Games() {
  const { t } = useI18n();
  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('gamesTitle')} subtitle={t('gamesSubtitle')} />
      <BubbleGame />
      <PaintSkyGame />
      <StoneStackGame />
      <ColourPatternGame />
      <MemoryGame />
      <p className="px-2 text-xs leading-relaxed text-slate-500">{t('gamesNote')}</p>
    </div>
  );
}
