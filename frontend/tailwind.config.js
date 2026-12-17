/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        calm: {
          50: '#f2f7fd',
          100: '#e4eefb',
          200: '#c9dff7',
          300: '#a3c8f0',
          400: '#6fa6e3',
          500: '#4c86d1',
          600: '#386cb8',
          700: '#2d5795',
          800: '#294a7a',
          900: '#263f66',
        },
        sage: {
          50: '#f1f8f4',
          100: '#dff0e5',
          200: '#c1e1cd',
          300: '#95cbac',
          400: '#63ae84',
          500: '#439066',
          600: '#317351',
          700: '#285c42',
          800: '#224a36',
          900: '#1d3e2e',
        },
        lavender: {
          50: '#f6f4fc',
          100: '#eeeaf9',
          200: '#dfd8f3',
          300: '#c8bbea',
          400: '#ab96dc',
          500: '#9075cd',
          600: '#7a5eb8',
          700: '#674e9b',
          800: '#57427f',
          900: '#49386a',
        },
      },
      fontFamily: {
        sans: ['"Segoe UI"', 'system-ui', '-apple-system', 'Roboto', 'Arial', 'sans-serif'],
      },
      boxShadow: {
        soft: '0 6px 24px -10px rgba(38, 63, 102, 0.25)',
      },
      keyframes: {
        'breathe-in': {
          '0%, 100%': { transform: 'scale(0.85)' },
          '50%': { transform: 'scale(1.08)' },
        },
        'fade-up': {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        breathe: 'breathe-in 4s ease-in-out infinite',
        'fade-up': 'fade-up 0.35s ease-out both',
      },
    },
  },
  plugins: [],
};
