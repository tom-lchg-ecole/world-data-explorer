/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#13231F',
        paper: '#F6F8F5',
        surface: '#FFFFFF',
        line: '#D7DFDA',
        muted: '#5C6C66',
        atlas: '#12715B',
        'atlas-deep': '#0B5545',
        'atlas-pale': '#E6F1ED',
        signal: '#C67A25',
        danger: '#B4413C',
      },
      borderRadius: {
        control: '8px',
        board: '14px',
      },
      fontFamily: {
        sans: ['Arial', 'Helvetica', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
