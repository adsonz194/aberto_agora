/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templates/**/*.html',
    './apps/**/templates/**/*.html',
    './static/js/**/*.js',
  ],
  theme: {
    extend: {
      colors: {
        // Paleta Aberto Agora
        primary: {
          50: '#fdf2f2',
          100: '#fce4e4',
          200: '#f8c9c9',
          300: '#f2a0a0',
          400: '#eb6d6d',
          500: '#e03e3e',  // Bordô principal
          600: '#c42b2b',
          700: '#9d2121',
          800: '#801d1d',
          900: '#691c1c',
          950: '#3a0d0d',
        },
        secondary: {
          50: '#fefdf8',
          100: '#fdfaf0',
          200: '#fbf3d9',
          300: '#f8e9ad',
          400: '#f4db7a',
          500: '#f0cd4d',  // Dourado
          600: '#e8b82b',
          700: '#c58d1f',
          800: '#9f6d1d',
          900: '#80561b',
          950: '#452c0a',
        },
        background: {
          50: '#fefdf8',
          100: '#fdfaf0',  // Creme
          200: '#fbf3d9',
          300: '#f8e9ad',
        },
        surface: {
          50: '#ffffff',
          100: '#fefdf8',
          200: '#fdfaf0',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['Poppins', 'system-ui', 'sans-serif'],
      },
      container: {
        center: true,
        padding: '1.5rem',
        screens: {
          sm: '640px',
          md: '768px',
          lg: '1024px',
          xl: '1280px',
          '2xl': '1400px',
        },
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
        'slide-down': 'slideDown 0.3s ease-out',
        'pulse-soft': 'pulseSoft 2s infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        slideDown: {
          '0%': { transform: 'translateY(-10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.7' },
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
    require('@tailwindcss/aspect-ratio'),
  ],
}