/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eff6ff',
          100: '#dbeafe',
          500: '#3b82f6',
          600: '#2457d6',
          700: '#1d4ed8',
          900: '#172b4d',
        },
        surface: '#f5f7fb',
      },
      boxShadow: {
        card: '0 4px 20px rgba(23, 43, 77, 0.05)',
      },
    },
  },
  plugins: [],
}
