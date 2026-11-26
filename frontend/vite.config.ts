import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    // Без этого Vite отклоняет запросы с адресов туннелей (loca.lt, ngrok, cloudflared).
    allowedHosts: true,
    proxy: {
      // Frontend ходит в /api, Vite пересылает запросы в backend.
      // Так наружу (в туннель) нужно открывать только порт frontend.
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
