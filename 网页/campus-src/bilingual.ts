// 漫游首页、实时监控、设备图鉴共用的中英文写法。当前语言看 <html data-lang>，由 campus.ts 的 setLang 写，切换后它调用 langChanged()。
//   bi()            HTML 里中英各写一份，模板的样式按 data-lang 只显示一份，切换时不用重画
//   tip() setTip()  按钮、输入框的 title 和 aria-label，切换时统一改写
//   onLang()        放不下两份的（下拉选项、占位文字、用 tr() 拼出来的句子），登记一个重写函数
const root = document.documentElement;
export const isEn = () => root.dataset.lang === 'en';
export const tr = (zh: string, en: string) => (isEn() ? en : zh);
export const bi = (zh: string, en: string) => `<span lang="zh">${zh}</span><span lang="en">${en}</span>`;
export const tip = (zh: string, en: string) => `data-tip-zh="${zh}" data-tip-en="${en}" title="${tr(zh, en)}" aria-label="${tr(zh, en)}"`;
/** 按钮上已经有字的只改 title，不另设 aria-label。 */
export function setTip(el: HTMLElement, zh: string, en: string) {
  el.dataset.tipZh = zh; el.dataset.tipEn = en;
  showTip(el);
}
function showTip(el: HTMLElement) {
  const text = tr(el.dataset.tipZh!, el.dataset.tipEn!);
  el.title = text;
  if (el.hasAttribute('aria-label')) el.setAttribute('aria-label', text);
}

const jobs: (() => void)[] = [];
/** 登记时先跑一次，以后每次切换再跑。 */
export function onLang(job: () => void) { jobs.push(job); job(); }
export function langChanged() {
  document.querySelectorAll<HTMLElement>('[data-tip-zh]').forEach(showTip);
  for (const job of jobs) job();
}
/** 切换按钮：显示另一种语言，点了等于点顶栏的 中文 / EN。 */
export const langButton = (id: string) => `<button id="${id}" type="button" ${tip('Switch to English', '切换到中文')}>${bi('EN', '中文')}</button>`;
export function switchLang() {
  document.querySelector<HTMLElement>(`#langs [data-v="${isEn() ? 'zh' : 'en'}"]`)!.click();
}
