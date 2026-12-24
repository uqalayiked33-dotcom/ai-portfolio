import { useCallback, useEffect, useState } from 'react';
import { supabase } from '@/lib/supabase';
import type { Evaluation, Profile, RecordWithExtras, TrainingRecord } from '@/types/db';

export function useMembers() {
  const [members, setMembers] = useState<Profile[]>([]);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    const { data, error } = await supabase
      .from('profiles')
      .select('*')
      .eq('role', 'member')
      .order('full_name');
    if (!error && data) setMembers(data as Profile[]);
    setLoading(false);
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { members, loading, reload };
}

export function useRecords(userId: string | null, start?: string, end?: string) {
  const [records, setRecords] = useState<TrainingRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    if (!userId) {
      setRecords([]);
      setLoading(false);
      return;
    }
    let query = supabase
      .from('training_records')
      .select('*')
      .eq('user_id', userId)
      .order('created_at', { ascending: false });
    if (start) query = query.gte('created_at', start);
    if (end) query = query.lt('created_at', end);
    const { data, error } = await query;
    if (!error && data) setRecords(data as TrainingRecord[]);
    else if (error) console.warn('load records error', error.message);
    setLoading(false);
  }, [userId, start, end]);

  useEffect(() => {
    setLoading(true);
    reload();
  }, [reload]);

  return { records, loading, reload };
}

/** 记录列表 + 关联任务标题 + 评价 */
export async function fetchRecordsWithExtras(
  userId: string,
  start?: string,
  end?: string,
): Promise<RecordWithExtras[]> {
  let q = supabase
    .from('training_records')
    .select('*, evaluation:evaluations(*)')
    .eq('user_id', userId)
    .order('created_at', { ascending: false });
  if (start) q = q.gte('created_at', start);
  if (end) q = q.lt('created_at', end);
  const { data, error } = await q;
  if (error) {
    console.warn('fetchRecordsWithExtras error', error.message);
    return [];
  }
  const rows = (data ?? []) as Array<TrainingRecord & { evaluation: Evaluation | Evaluation[] | null }>;
  const taskIds = Array.from(new Set(rows.map((r) => r.task_id).filter(Boolean))) as string[];
  const taskMap = new Map<string, string>();
  if (taskIds.length) {
    const { data: tasks } = await supabase.from('training_tasks').select('id,title').in('id', taskIds);
    (tasks ?? []).forEach((t) => taskMap.set(t.id, t.title));
  }
  return rows.map((r) => {
    const ev = Array.isArray(r.evaluation) ? (r.evaluation[0] ?? null) : (r.evaluation ?? null);
    return {
      ...r,
      task_title: r.task_id ? taskMap.get(r.task_id) ?? '练习' : '自由练习',
      evaluation: ev,
    };
  });
}

export async function fetchEvaluationForRecord(recordId: string): Promise<Evaluation | null> {
  const { data, error } = await supabase
    .from('evaluations')
    .select('*')
    .eq('record_id', recordId)
    .maybeSingle();
  if (error) {
    console.warn('fetch evaluation error', error.message);
    return null;
  }
  return (data as Evaluation) ?? null;
}
