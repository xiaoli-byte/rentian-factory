import type { MessageInstance } from 'antd/es/message/interface';

/** 全局提示：由 App 组件里的 antd App.useApp() 注入，提示样式跟随主题 */
let inst: MessageInstance | null = null;
export const setMessage = (m: MessageInstance) => { inst = m; };
export const msg = {
  success: (t: string) => inst?.success(t),
  error: (t: string) => inst?.error(t),
  info: (t: string) => inst?.info(t),
};
