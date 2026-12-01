import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // Leer variables del .env raíz en Node.js (sin prefijo VITE_) para inyectar X-API-Key solo en el servidor proxy
  const rootEnv = loadEnv(mode, path.resolve(__dirname, '..'), '')
  const apiKey = process.env.API_KEY || rootEnv.API_KEY || ''

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, 'src'),
        '@locales': path.resolve(__dirname, '../locales')
      }
    },
    server: {
      port: 3000,
      open: true,
      proxy: {
        '/api': {
          target: 'http://localhost:5001',
          changeOrigin: true,
          secure: false,
          headers: apiKey ? { 'X-API-Key': apiKey } : {}
        }
      }
    }
  }
})
