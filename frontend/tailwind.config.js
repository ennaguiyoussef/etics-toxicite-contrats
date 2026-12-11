/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        cream: '#EEE3B0',
        paper: '#FFFDF4',
        plum: '#290044',
        violet: '#500071',
        orchid: '#8A2A78',
        line: '#D6C99A',
        ink: '#290044',
        muted: '#695D70',
        emerald: '#1E4D2B',
        mint: '#1E4D2B',
        panel: '#FFFDF4',
      },
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'Inter', 'ui-sans-serif', 'system-ui'],
        display: ['Plus Jakarta Sans', 'Inter', 'ui-sans-serif', 'system-ui'],
      },
      boxShadow: {
        soft: '0 8px 28px rgba(41,0,68,.07)',
        glow: '0 0 32px rgba(138,42,120,.16)',
      },
    },
  },
  plugins: [],
};
