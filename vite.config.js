import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/react') || id.includes('node_modules/scheduler')) {
            return 'vendor-react';
          }
          if (id.includes('node_modules/katex')) {
            return 'vendor-katex';
          }
          if (id.includes('/src/data/lessons/')) {
            return 'data-lessons';
          }
          if (id.includes('/src/data/questions/')) {
            return 'data-bank';
          }
          if (id.includes('/src/data/exams/')) {
            return 'data-exams';
          }
          return undefined;
        },
      },
    },
  },
});
