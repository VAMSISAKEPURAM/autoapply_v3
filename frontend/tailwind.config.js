/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        bg: {
          primary: '#080B14',
          secondary: '#0D1220',
          elevated: '#121A2B',
          card: '#151F33',
        },
        accent: {
          primary: '#7567FF',
          secondary: '#A78BFA',
          cyan: '#35C8F4',
          success: '#22C58B',
          warning: '#F5B942',
          error: '#F16D78',
        },
        border: {
          subtle: 'rgba(255, 255, 255, 0.08)',
          strong: 'rgba(255, 255, 255, 0.14)',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        'glow-primary': '0 0 32px -8px rgba(117, 103, 255, 0.45)',
        'glow-cyan': '0 0 28px -8px rgba(53, 200, 244, 0.35)',
        'card': '0 10px 30px -10px rgba(0, 0, 0, 0.55)',
      },
    },
  },
  plugins: [],
};
