/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      colors: {
        navy: {
          900: '#102A43',
          800: '#1D3B58',
          700: '#2A4E73',
        },
        brand: {
          blue: '#176BCA',
          teal: '#008F83',
          bg: '#F6F8FC',
        },
      },
    },
  },
  plugins: [],
}
