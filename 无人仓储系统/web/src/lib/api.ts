import { io, type Socket } from 'socket.io-client';
import { msg } from './notify';

const TOKEN_KEY = 'wms.token';

export function getToken() { try { return localStorage.getItem(TOKEN_KEY) || ''; } catch { return ''; } }
export function setToken(t: string) { try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY); } catch { /* 忽略 */ } }

export class ApiError extends Error { constructor(public status: number, msg: string) { super(msg); } }

let onUnauthorized: () => void = () => undefined;
export function setUnauthorizedHandler(fn: () => void) { onUnauthorized = fn; }

export async function api<T = any>(path: string, opt: { method?: string; body?: unknown; query?: Record<string, unknown> } = {}): Promise<T> {
  const qs = opt.query ? '?' + new URLSearchParams(Object.entries(opt.query).filter(([, v]) => v !== undefined && v !== null && v !== '').map(([k, v]) => [k, String(v)])).toString() : '';
  const res = await fetch(`/api${path}${qs}`, {
    method: opt.method || (opt.body ? 'POST' : 'GET'),
    headers: { 'Content-Type': 'application/json', ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}) },
    body: opt.body ? JSON.stringify(opt.body) : undefined,
  });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  const m = data?.message, err: string = Array.isArray(m) ? m.join('；') : m;
  // 401 用后端给的原因（密码不对、账号已停用、登录已失效）
  if (res.status === 401) { onUnauthorized(); throw new ApiError(401, err || '登录已过期，请重新登录'); }
  if (!res.ok) throw new ApiError(res.status, err || `请求失败（${res.status}）`);
  return data as T;
}

let socket: Socket | null = null;
export function rt(): Socket {
  if (!socket) {
    // 每次连接（含重连）都取当前 token：改密码后 token 会换
    socket = io({ path: '/socket.io', auth: (cb) => cb({ token: getToken() }), transports: ['websocket'] });
    // 账号被停用、密码被重置、角色被修改时，后端发 logout 后断开连接
    socket.on('logout', (m: string) => { msg.info(m); onUnauthorized(); });
  }
  return socket;
}
export function closeRt() { socket?.disconnect(); socket = null; }
