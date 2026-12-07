import type { Rule } from 'antd/es/form';

/** 和后端 server/src/common/security.ts 的 passwordProblem 保持一致；以后端校验为准 */
export const PASSWORD_HINT = '8–64 位，同时包含字母和数字，不能和账号相同';

export function passwordProblem(pw: string, username = '') {
  if (pw.length < 8) return '密码至少 8 位';
  if (pw.length > 64) return '密码最多 64 位';
  if (!/[A-Za-z]/.test(pw) || !/[0-9]/.test(pw)) return '密码要同时包含字母和数字';
  if (username && pw.toLowerCase() === username.toLowerCase()) return '密码不能和账号相同';
  return null;
}

/** 表单校验规则；username 从表单或当前账号取 */
export function passwordRules(username: (form: { getFieldValue(name: string): any }) => string = () => ''): Rule[] {
  return [
    { required: true, message: '请输入密码' },
    (form) => ({
      validator: (_, v?: string) => {
        const p = v ? passwordProblem(v, username(form)) : null;
        return p ? Promise.reject(new Error(p)) : Promise.resolve();
      },
    }),
  ];
}

/** 随机密码：12 位，去掉容易看错的 0 O 1 l I */
const CHARS = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
export function genPassword(len = 12) {
  for (;;) {
    const s = Array.from(crypto.getRandomValues(new Uint32Array(len)), (x) => CHARS[x % CHARS.length]).join('');
    if (/[A-Za-z]/.test(s) && /[0-9]/.test(s)) return s;
  }
}
