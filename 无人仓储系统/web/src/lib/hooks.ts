import { useCallback, useEffect, useRef, useState } from 'react';
import { msg as message } from './notify';
import { api, rt } from './api';

/** 加载接口数据；deps 变化或调用 reload 时重新加载 */
export function useApi<T>(path: string | null, query?: Record<string, unknown>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(false);
  const qs = JSON.stringify(query ?? {});
  const load = useCallback(async () => {
    if (!path) return;
    setLoading(true);
    try { setData(await api<T>(path, { query })); } catch (e: any) { message.error(e.message); } finally { setLoading(false); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, qs]);
  useEffect(() => { load(); }, [load, ...deps]);
  return { data, loading, reload: load, setData };
}

/** 订阅实时推送事件 */
export function useRt<T = any>(event: string, fn: (d: T) => void) {
  const ref = useRef(fn);
  ref.current = fn;
  useEffect(() => {
    const s = rt();
    const h = (d: T) => ref.current(d);
    s.on(event, h);
    return () => { s.off(event, h); };
  }, [event]);
}

/** 事件到来时节流刷新（避免每条事件都请求一次） */
export function useRtReload(events: string[], reload: () => void, ms = 1500) {
  const t = useRef<number | null>(null);
  const r = useRef(reload);
  r.current = reload;
  useEffect(() => {
    const s = rt();
    const h = () => { if (t.current) return; t.current = window.setTimeout(() => { t.current = null; r.current(); }, ms); };
    events.forEach((e) => s.on(e, h));
    return () => { events.forEach((e) => s.off(e, h)); if (t.current) clearTimeout(t.current); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [events.join(','), ms]);
}

/** 执行一个改数据的操作并提示结果 */
export async function act(fn: () => Promise<unknown>, ok = '已完成') {
  try { await fn(); message.success(ok); return true; } catch (e: any) { message.error(e.message); return false; }
}
