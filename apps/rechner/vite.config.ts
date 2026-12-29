import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from 'tailwindcss'
import autoprefixer from 'autoprefixer'
import { resolve } from 'path'
export default defineConfig({
  base: './',
  cacheDir: '.vite-cache',
  plugins: [react()],
  css: { postcss: { plugins: [tailwindcss, autoprefixer] } },
  resolve: { alias: { '@': resolve(__dirname, 'src') } },
  build: { outDir: '../../skills/rechner/app', emptyOutDir: true },
  server: { host: '127.0.0.1' },
  test: { pool: 'forks', maxWorkers: 2, minWorkers: 1 },
})
