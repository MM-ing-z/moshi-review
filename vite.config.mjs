import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import AutoImport from 'unplugin-auto-import/vite';
import Components from 'unplugin-vue-components/vite';
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers';
import { fileURLToPath, URL } from 'node:url';

const src = fileURLToPath(new URL('./frontend', import.meta.url));

export default defineConfig({
  plugins: [
    vue(),
    AutoImport({ resolvers: [ElementPlusResolver()] }),
    Components({ resolvers: [ElementPlusResolver()] }),
  ],
  root: src,
  base: '/static/',
  build: {
    outDir: fileURLToPath(new URL('./web', import.meta.url)),
    emptyOutDir: true,
    assetsDir: 'assets',
    chunkSizeWarningLimit: 800,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/element-plus')) return 'element-plus';
          if (id.includes('node_modules/@vue') || id.includes('node_modules/vue')) return 'vue';
          if (id.includes('node_modules/lodash-es')) return 'lodash';
          if (id.includes('node_modules/dayjs')) return 'dayjs';
          return undefined;
        },
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8765',
      '/reports': 'http://127.0.0.1:8765',
    },
  },
});