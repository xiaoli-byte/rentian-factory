import * as fs from 'fs';
import * as path from 'path';
import { randomBytes } from 'crypto';

/** 读取 server/.env；没有设置 JWT_SECRET 时生成一个，保存在 data/jwt.secret */
const root = path.resolve(__dirname, '..');
const envFile = path.join(root, '.env');
if (fs.existsSync(envFile)) {
  try { (process as any).loadEnvFile(envFile); } catch { /* 忽略 */ }
}
fs.mkdirSync(path.join(root, 'data'), { recursive: true });
if (!process.env.JWT_SECRET) {
  const f = path.join(root, 'data', 'jwt.secret');
  if (!fs.existsSync(f)) fs.writeFileSync(f, randomBytes(32).toString('hex'));
  process.env.JWT_SECRET = fs.readFileSync(f, 'utf8').trim();
}
export const ROOT = root;
