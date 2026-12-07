import dayjs from 'dayjs';
import { C } from './theme';

export const TASK_TYPE: Record<string, string> = {
  TRANSPORT: '机台转运', PUTAWAY: '入库上架', RETRIEVE: '出库取箱', RETURN: '余箱回库', EMPTY_RETURN: '空箱回流', EMPTY_SUPPLY: '空箱补给',
};
export const TASK_STATUS: Record<string, { text: string; color: string }> = {
  pending: { text: '待执行', color: 'default' }, assigned: { text: '已分配', color: 'processing' }, running: { text: '执行中', color: 'processing' },
  done: { text: '完成', color: 'success' }, failed: { text: '失败', color: 'error' }, cancelled: { text: '已取消', color: 'default' },
};
export const ROBOT_STATUS: Record<string, { text: string; color: string }> = {
  busy: { text: '运行中', color: C.info }, idle: { text: '空闲', color: C.idle }, charging: { text: '充电中', color: C.warning },
  paused: { text: '暂停', color: '#7a6fb0' }, fault: { text: '故障', color: C.error }, offline: { text: '离线', color: '#5b6266' },
};
export const ORDER_STATUS: Record<string, { text: string; color: string }> = {
  open: { text: '待分配', color: 'default' }, picking: { text: '拣选中', color: 'processing' }, done: { text: '完成', color: 'success' },
  short: { text: '缺货', color: 'warning' }, cancelled: { text: '已取消', color: 'default' },
};
export const TOTE_STATE: Record<string, string> = { empty: '空箱', filling: '装箱中', full: '满箱', partial: '余箱' };
export const SLOT_STATUS: Record<string, string> = { empty: '空', occupied: '有箱', reserved_in: '预留入库', reserved_out: '预留出库' };
export const ROLE: Record<string, string> = { admin: '管理员', manager: '仓库主管', operator: '工作站操作员' };

/** 位置写法 → 中文 */
export function loc(s?: string | null) {
  if (!s) return '—';
  const [k, a, b] = s.split(':');
  switch (k) {
    case 'slot': return `货架 ${a}`;
    case 'cell': return `注塑机 ${a}${b === 'box' ? ' 装箱位' : b ? ' 缓存位' : ''}`;
    case 'amr': return `${a}${b != null ? ' 车顶' : ''}`;
    case 'acr': return `${a}${b === 'car' ? ' 取箱机构' : b ? ' 背篓' : ''}`;
    case 'conveyor': return `入库输送线${a ? ' ' + a + ' 口' : ''}`;
    case 'inbound': return '入库口';
    case 'stand': return '空箱回流架';
    case 'station': return `工作站 ${a}`;
    case 'unassigned': return '待分配箱位';
    default: return s;
  }
}
export function toteLoc(t: { locType: string; locRef?: string | null }) { return loc(`${t.locType}${t.locRef ? ':' + t.locRef : ''}`); }

export const dt = (v?: string | Date | null) => (v ? dayjs(v).format('MM-DD HH:mm:ss') : '—');
export const d = (v?: string | Date | null) => (v ? dayjs(v).format('YYYY-MM-DD') : '—');
export function dur(sec: number) {
  if (sec < 60) return `${sec} 秒`;
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  return h ? `${h} 时 ${m} 分` : `${m} 分 ${s} 秒`;
}
export const n = (v: number) => (v ?? 0).toLocaleString('zh-CN');
export const pct = (v: number) => `${Math.round((v || 0) * 100)}%`;
