module.exports = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        void: '#050505',
        cyan: '#00f3ff',
        magenta: '#ff4dff',
        plasma: '#7c3aed',
        glass: 'rgba(255,255,255,0.06)',
        'glass-strong': 'rgba(255,255,255,0.10)',
      },
      boxShadow: {
        glass: '0 0 0 1px rgba(255,255,255,0.10) inset, 0 18px 50px rgba(0,0,0,0.55)',
        neon: '0 0 0 1px rgba(0,243,255,0.35) inset, 0 0 24px rgba(0,243,255,0.25)',
      },
      borderRadius: {
        xl2: '1.25rem',
      },
      keyframes: {
        shimmer: {
          '0%': { transform: 'translateX(-100%)' },
          '100%': { transform: 'translateX(100%)' },
        },
      },
      animation: {
        shimmer: 'shimmer 1.3s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
