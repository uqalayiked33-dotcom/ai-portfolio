import { supabase } from '@/lib/supabase';
import { safeError } from '@/lib/utils';

/** 调用后端 Edge Function；函数一律返回 { ok:true } | { ok:false, error } */
export async function callEdgeFunction<T = { ok: true }>(
  name: string,
  payload: Record<string, unknown>,
): Promise<T> {
  const { data, error } = await supabase.functions.invoke(name, { body: payload });
  if (error) {
    let msg = error.message || '调用失败';
    try {
      const ctx = (error as unknown as { context?: { text(): Promise<string> } }).context;
      if (ctx) {
        const parsed = JSON.parse(await ctx.text());
        if (parsed?.error) msg = parsed.error;
      }
    } catch {}
    throw new Error(msg);
  }
  if (!data || typeof data !== 'object' || !('ok' in data)) {
    throw new Error('后端返回异常');
  }
  const res = data as { ok: boolean; error?: string };
  if (!res.ok) throw new Error(res.error || '操作失败');
  return data as T;
}

export async function createMember(input: {
  phone: string;
  full_name: string;
  department: string;
  instrument: string;
  password: string;
}): Promise<void> {
  await callEdgeFunction('create-member', input);
}

export async function resetMemberPassword(userId: string, password: string): Promise<void> {
  await callEdgeFunction('create-member', { action: 'reset_password', user_id: userId, password });
}

export async function deleteMember(userId: string): Promise<void> {
  await callEdgeFunction('create-member', { action: 'delete_member', user_id: userId });
}

export { safeError };
