/**
 * 选用写实版数字孪生和货架视图。原 vite.config.ts 与业务代码保持不变。
 * npm run dev -- --config vite.documentary.config.mts
 * npm run build -- --config vite.documentary.config.mts
 */
import { defineConfig, mergeConfig } from 'vite';
import base from './vite.config';
import { patchWarehouse } from './src/twin/warehousePatch.mts';

export default mergeConfig(base, defineConfig({
  plugins: [{
    name: 'warehouse-documentary',
    enforce: 'pre',
    transform(code, id) {
      const file = id.split('?')[0];
      if (!/[/\\]src[/\\]twin[/\\](scene\.ts|Twin3D\.tsx|Rack3D\.tsx)$/.test(file)) return;
      return { code: patchWarehouse(code, file), map: null };
    },
  }],
  build: { outDir: 'dist-documentary' },
}));
