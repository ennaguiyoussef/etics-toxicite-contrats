/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: { DEFAULT: '#330072', dark: '#250052', soft: '#F3ECF8' },
        primary: { DEFAULT: '#8C0DCE', dark: '#760AAF', soft: '#F8EEFC' },
        attention: { DEFAULT: '#EC5F0A', soft: '#FFF2E8' },
        canvas: '#F7EEE5',
        gold: { DEFAULT: '#F3B33E', soft: '#FFF6DE' },
        ink: '#251B30',
        muted: '#766D7C',
        line: '#E9DFD7',
        surface: '#FFFFFF',
        'surface-warm': '#FFFCF9',
        critical: { DEFAULT: '#B42318', soft: '#FEF2F2', line: '#FECACA' },
        warning: { DEFAULT: '#B45309', soft: '#FFF7ED', line: '#FED7AA' },
        success: { DEFAULT: '#047857', soft: '#ECFDF3', line: '#A7F3D0' },
        unknown: { DEFAULT: '#6B7280', soft: '#F3F4F6', line: '#D1D5DB' },
      },
      fontFamily: {
        sans: ['DM Sans', 'Inter', 'ui-sans-serif', 'system-ui'],
        display: ['Plus Jakarta Sans', 'Inter', 'ui-sans-serif', 'system-ui'],
      },
      boxShadow: {
        soft: '0 10px 30px rgba(51,0,114,.045)',
        card: '0 14px 35px rgba(51,0,114,.07)',
        popover: '0 18px 50px rgba(37,27,48,.14)',
      },
      borderRadius: { '4xl': '2rem' },
    },
  },
  plugins: [],
};
