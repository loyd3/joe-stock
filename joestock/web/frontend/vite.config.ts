import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import path from 'node:path';
import AutoImport from 'unplugin-auto-import/vite';
import Components from 'unplugin-vue-components/vite';
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers';

// 检查是否为开发模式
const isDev = process.env.NODE_ENV === 'development';

export default defineConfig({
  base: '/joestock/',
  plugins: [
    vue({
      // 启用 Vue 的 HMR
      reactivityTransform: false
    }),
    AutoImport({
      imports: ['vue', 'vue-router', 'pinia'],
      dts: 'src/auto-imports.d.ts',
      resolvers: [ElementPlusResolver()]
    }),
    Components({
      dts: 'src/components.d.ts',
      resolvers: [ElementPlusResolver()]
    })
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src')
    }
  },
  server: {
    host: '0.0.0.0',
    port: 9988,
    strictPort: false,
    // HMR 配置
    hmr: {
      host: 'localhost',
      port: 9988,
      protocol: 'ws',
      clientPort: 9988
    },
    // 文件监听配置
    watch: {
      usePolling: false,
      interval: 100,
      ignored: ['**/node_modules/**', '**/dist/**']
    },
    // 代理配置 - 将 API 请求代理到后端
    proxy: {
      '/joestock/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        secure: false,
        ws: true // 启用 WebSocket 代理，用于 HMR
      }
    },
    // 开发服务器中间件
    middlewareMode: false,
    // 启用 CORS（如果需要）
    cors: true
  },
  build: {
    outDir: '../static/dist',
    emptyOutDir: true,
    assetsDir: 'assets',
    rollupOptions: {
      output: {
        entryFileNames: 'assets/[name].js',
        chunkFileNames: 'assets/[name].js',
        assetFileNames: 'assets/[name][extname]'
      }
    }
  }
});

