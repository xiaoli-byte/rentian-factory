import { theme as antdTheme, type ThemeConfig } from 'antd';

/**
 * 配色：暖灰纸面 + 石板蓝绿主色，开颜红只用在标志和少量重点数字上。
 * 状态色（成功/警告/错误）只表达状态，不做装饰。
 */
export const C = {
  brand: '#d6404e',
  primary: '#2d5566',
  info: '#3d7ea6',
  success: '#2f9461',
  warning: '#c98a12',
  error: '#c8323f',
  idle: '#8a948f',
};

export const SCENE = {
  light: { bg: '#e9e7e1', ground: '#c9c6bd', floor1: '#dcdad4', floor2: '#cdd5cf', fog: '#e9e7e1' },
  dark: { bg: '#1a1e22', ground: '#24292d', floor1: '#2c3236', floor2: '#2a3330', fog: '#1a1e22' },
};

/**
 * 箱位颜色（平面图和 3D 共用）：满箱、余箱用主色的深浅（浅色主题越深越满，深色主题越亮越满）；
 * 存放的空箱用不饱和的灰蓝，深色主题下要和空位的底色拉开
 */
export function slotPalette(dark: boolean) {
  return dark
    ? { full: '#5b9cb0', partial: '#3f7080', emptyTote: '#6b7b80', reservedIn: '#3aa872', reservedOut: '#e0525f', locked: '#d9a02a' }
    : { full: '#2d5566', partial: '#7b9ea9', emptyTote: '#c5d4d8', reservedIn: '#2f9461', reservedOut: '#d6404e', locked: '#c98a12' };
}

/** 按背景色判断当前是不是深色主题 */
export function isDarkBg(hex: string) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return false;
  const n = parseInt(m[1], 16);
  return 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255) < 110;
}

export function antTheme(dark: boolean): ThemeConfig {
  return {
    algorithm: dark ? antdTheme.darkAlgorithm : antdTheme.defaultAlgorithm,
    token: {
      colorPrimary: dark ? '#4f8fa3' : C.primary,
      colorInfo: C.info,
      colorSuccess: C.success,
      colorWarning: C.warning,
      colorError: C.error,
      colorBgLayout: dark ? '#15181b' : '#f2f1ed',
      colorBgContainer: dark ? '#1d2125' : '#ffffff',
      colorBorderSecondary: dark ? '#2b3035' : '#e6e3dc',
      borderRadius: 6,
      fontFamily: '"PingFang SC", "Microsoft YaHei", "Noto Sans SC", system-ui, sans-serif',
      fontSize: 14,
    },
    components: {
      Layout: { siderBg: dark ? '#121518' : '#25343c', headerBg: dark ? '#1d2125' : '#ffffff', headerHeight: 52, headerPadding: '0 16px' },
      Menu: { darkItemBg: dark ? '#121518' : '#25343c', darkSubMenuItemBg: dark ? '#0f1214' : '#1f2c33', darkItemSelectedBg: dark ? '#2b4651' : '#3a5562' },
      Table: { headerBg: dark ? '#22272b' : '#f6f5f1' },
    },
  };
}

export const MONO = '"IBM Plex Mono", "JetBrains Mono", Consolas, monospace';
