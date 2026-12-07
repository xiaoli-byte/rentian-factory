import { randomBytes, scryptSync, timingSafeEqual } from 'crypto';

export function hashPassword(pw: string) {
  const salt = randomBytes(16).toString('hex');
  const hash = scryptSync(pw, salt, 32).toString('hex');
  return `${salt}:${hash}`;
}

/** 密码规则：8–64 位，同时有字母和数字，不能和账号相同。不符合时返回原因 */
export function passwordProblem(pw: string, username = '') {
  if (typeof pw !== 'string' || pw.length < 8) return '密码至少 8 位';
  if (pw.length > 64) return '密码最多 64 位';
  if (!/[A-Za-z]/.test(pw) || !/[0-9]/.test(pw)) return '密码要同时包含字母和数字';
  if (username && pw.toLowerCase() === username.toLowerCase()) return '密码不能和账号相同';
  return null;
}

export function verifyPassword(pw: string, stored: string) {
  const [salt, hash] = (stored || '').split(':');
  if (!salt || !hash) return false;
  const a = Buffer.from(hash, 'hex'), b = scryptSync(pw, salt, 32);
  return a.length === b.length && timingSafeEqual(a, b);
}
