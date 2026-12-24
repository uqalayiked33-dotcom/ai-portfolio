export function toDateStr(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function nowDateStr(): string {
  return toDateStr(new Date());
}

export function localDateStrFromIso(iso: string): string {
  return toDateStr(new Date(iso));
}

export function formatTime(iso: string): string {
  const d = new Date(iso);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

export function formatDuration(sec: number): string {
  if (!sec || sec <= 0) return '0:00';
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function formatDurationCn(sec: number): string {
  if (!sec || sec <= 0) return '—';
  if (sec < 60) return `${sec} 秒`;
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return s > 0 ? `${m}分${s}秒` : `${m}分钟`;
}

/** 连续训练天数：截至今天（若今天未练则从昨天起算）的连续天数 */
export function calculateStreak(dateStrs: string[]): number {
  const set = new Set(dateStrs);
  if (set.size === 0) return 0;
  const cursor = new Date();
  if (!set.has(toDateStr(cursor))) cursor.setDate(cursor.getDate() - 1);
  let count = 0;
  while (set.has(toDateStr(cursor))) {
    count += 1;
    cursor.setDate(cursor.getDate() - 1);
  }
  return count;
}

/** 某月的起止 ISO 时间（用于查询记录） */
export function monthRange(monthDate: Date): { start: string; end: string } {
  const y = monthDate.getFullYear();
  const m = monthDate.getMonth();
  const start = new Date(y, m, 1, 0, 0, 0);
  const end = new Date(y, m + 1, 1, 0, 0, 0);
  return { start: start.toISOString(), end: end.toISOString() };
}

export function safeError(e: unknown): string {
  if (e instanceof Error) return e.message;
  return String(e);
}

/** 手机号伪邮箱域名（与后端触发器/Edge Function 保持一致） */
export const PHONE_EMAIL_DOMAIN = 'phone.local';

/** 提取手机号纯数字（11 位）：处理 +86 / 空格 等格式 */
export function phoneDigits(p: string): string {
  const s = (p || '').replace(/\D/g, '');
  return (s.startsWith('86') ? s.slice(2) : s).slice(-11);
}

/** 手机号 → 伪邮箱：13800000000 → 13800000000@phone.local */
export function phoneToEmail(p: string): string {
  const d = phoneDigits(p);
  return d ? `${d}@${PHONE_EMAIL_DOMAIN}` : '';
}

/** 手机号标准化：统一为 +86 开头的 E.164 */
export function normalizePhone(p: string): string {
  return '+86' + phoneDigits(p);
}

/** 显示用手机号：138 0000 0000 */
export function formatPhone(p: string | null | undefined): string {
  if (!p) return '';
  const s = p.replace(/\D/g, '');
  const dig = s.startsWith('86') ? s.slice(2) : s;
  if (dig.length === 11) return dig.replace(/(\d{3})(\d{4})(\d{4})/, '$1 $2 $3');
  return p;
}
