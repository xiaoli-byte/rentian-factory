import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 开发时把 /api 和实时推送转到后端（默认 3200 端口，可用 WMS_API 环境变量改）
const api = process.env.WMS_API || 'http://localhost:3200';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': { target: api, changeOrigin: true },
      '/socket.io': { target: api, ws: true, changeOrigin: true },
    },
  },
  build: {
    chunkSizeWarningLimit: 2000,
    rollupOptions: { output: { manualChunks: { three: ['three'], echarts: ['echarts'], antd: ['antd', '@ant-design/icons'] } } },
  },
});
