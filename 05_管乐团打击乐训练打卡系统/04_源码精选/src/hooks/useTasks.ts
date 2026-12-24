import { useCallback, useEffect, useState } from 'react';
import { supabase } from '@/lib/supabase';
import type { AssignedTask, TrainingTask, TaskFormValues } from '@/types/db';
import { safeError } from '@/lib/utils';

/** 任务库全量（管理员管理用） */
export function useTasks() {
  const [tasks, setTasks] = useState<TrainingTask[]>([]);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    const { data, error } = await supabase
      .from('training_tasks')
      .select('*')
      .order('created_at', { ascending: false });
    if (!error && data) setTasks(data as TrainingTask[]);
    else if (error) console.warn('load tasks error', error.message);
    setLoading(false);
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  const createTask = useCallback(
    async (values: TaskFormValues): Promise<string> => {
      const { data, error } = await supabase
        .from('training_tasks')
        .insert({
          title: values.title,
          description: values.description,
          instrument: values.instrument,
          difficulty: values.difficulty,
          exercise_type: values.exercise_type,
          bpm_start: values.bpm_start,
          bpm_target: values.bpm_target,
          min_duration_sec: values.min_duration_sec,
          task_type: values.task_type,
        })
        .select('id')
        .single();
      if (error) throw new Error(safeError(error));
      return data.id;
    },
    [],
  );

  const updateTask = useCallback(
    async (id: string, values: TaskFormValues) => {
      const { error } = await supabase
        .from('training_tasks')
        .update({
          title: values.title,
          description: values.description,
          instrument: values.instrument,
          difficulty: values.difficulty,
          exercise_type: values.exercise_type,
          bpm_start: values.bpm_start,
          bpm_target: values.bpm_target,
          min_duration_sec: values.min_duration_sec,
          task_type: values.task_type,
        })
        .eq('id', id);
      if (error) throw new Error(safeError(error));
      await reload();
    },
    [reload],
  );

  const deleteTask = useCallback(
    async (id: string) => {
      const { error } = await supabase.from('training_tasks').delete().eq('id', id);
      if (error) throw new Error(safeError(error));
      await reload();
    },
    [reload],
  );

  return { tasks, loading, reload, createTask, updateTask, deleteTask };
}

/** 我的必练任务（定向分配 + 完成判定：有打卡记录即完成） */
export function useMyDirectedTasks(userId: string | null) {
  const [tasks, setTasks] = useState<AssignedTask[]>([]);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    if (!userId) {
      setTasks([]);
      setLoading(false);
      return;
    }
    const { data: assigns, error } = await supabase
      .from('task_assignments')
      .select('*, task:training_tasks(*)')
      .eq('user_id', userId);
    const { data: recs } = await supabase
      .from('training_records')
      .select('task_id')
      .eq('user_id', userId)
      .not('task_id', 'is', null);
    const doneIds = new Set((recs ?? []).map((r) => r.task_id));
    if (!error && assigns) {
      setTasks(
        assigns.map((a) => ({
          ...(a.task as TrainingTask),
          assigned_at: a.created_at,
          completed: doneIds.has(a.task_id),
        })),
      );
    } else if (error) {
      console.warn('load directed tasks error', error.message);
    }
    setLoading(false);
  }, [userId]);

  useEffect(() => {
    setLoading(true);
    reload();
  }, [reload]);

  return { tasks, loading, reload };
}

/** 自由任务库（全员可见） */
export function useFreeTasks() {
  const [tasks, setTasks] = useState<TrainingTask[]>([]);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    const { data, error } = await supabase
      .from('training_tasks')
      .select('*')
      .eq('task_type', 'free')
      .order('created_at', { ascending: false });
    if (!error && data) setTasks(data as TrainingTask[]);
    else if (error) console.warn('load free tasks error', error.message);
    setLoading(false);
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { tasks, loading, reload };
}

/** 定向任务全量（管理员分配弹窗用） */
export function useDirectedTasks() {
  const [tasks, setTasks] = useState<TrainingTask[]>([]);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    const { data, error } = await supabase
      .from('training_tasks')
      .select('*')
      .eq('task_type', 'directed')
      .order('created_at', { ascending: false });
    if (!error && data) setTasks(data as TrainingTask[]);
    setLoading(false);
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { tasks, loading, reload };
}

export async function fetchTask(id: string): Promise<TrainingTask | null> {
  const { data, error } = await supabase
    .from('training_tasks')
    .select('*')
    .eq('id', id)
    .maybeSingle();
  if (error || !data) {
    if (error) console.warn('fetch task error', error.message);
    return null;
  }
  return data as TrainingTask;
}

/** 某任务已分配的成员 id 列表 */
export async function fetchAssignmentsForTask(taskId: string): Promise<string[]> {
  const { data } = await supabase.from('task_assignments').select('user_id').eq('task_id', taskId);
  return (data ?? []).map((d) => d.user_id);
}

/** 某成员已分配的任务 id 列表 */
export async function fetchAssignmentsForMember(memberId: string): Promise<string[]> {
  const { data } = await supabase.from('task_assignments').select('task_id').eq('user_id', memberId);
  return (data ?? []).map((d) => d.task_id);
}

async function diffAssignments(
  key: 'task_id' | 'user_id',
  targetId: string,
  selectedIds: string[],
  assignerId: string,
) {
  const other = key === 'task_id' ? 'user_id' : 'task_id';
  const { data: existing } = await supabase
    .from('task_assignments')
    .select(other)
    .eq(key, targetId);
  const current = new Set((existing ?? []).map((e: Record<string, string>) => e[other]));
  const target = new Set(selectedIds);
  const toAdd = [...target].filter((id) => !current.has(id));
  const toRemove = [...current].filter((id) => !target.has(id));
  if (toRemove.length) {
    const { error } = await supabase
      .from('task_assignments')
      .delete()
      .eq(key, targetId)
      .in(other, toRemove);
    if (error) throw new Error(safeError(error));
  }
  if (toAdd.length) {
    const { error } = await supabase
      .from('task_assignments')
      .insert(toAdd.map((id) => ({ [key]: targetId, [other]: id, assigned_by: assignerId })));
    if (error) throw new Error(safeError(error));
  }
}

/** 设置某任务的分配成员（增删差异） */
export function setTaskAssignments(taskId: string, memberIds: string[], assignerId: string) {
  return diffAssignments('task_id', taskId, memberIds, assignerId);
}

/** 设置某成员分配的任务（增删差异） */
export function setMemberTaskAssignments(memberId: string, taskIds: string[], assignerId: string) {
  return diffAssignments('user_id', memberId, taskIds, assignerId);
}

/** 清空某任务的所有分配（改回自由任务时用） */
export async function clearTaskAssignments(taskId: string) {
  const { error } = await supabase.from('task_assignments').delete().eq('task_id', taskId);
  if (error) throw new Error(safeError(error));
}
