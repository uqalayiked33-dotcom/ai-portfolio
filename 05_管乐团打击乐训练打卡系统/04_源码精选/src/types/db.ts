export type Role = 'member' | 'admin';
export type TaskType = 'free' | 'directed';

export interface Profile {
  id: string;
  email: string;
  phone: string;
  full_name: string;
  department: string;
  instrument: string;
  role: Role;
  created_at: string;
}

export interface TrainingTask {
  id: string;
  title: string;
  description: string;
  instrument: string;
  difficulty: string;
  exercise_type: string;
  bpm_start: number;
  bpm_target: number;
  min_duration_sec: number;
  task_type: TaskType;
  created_by: string | null;
  created_at: string;
}

export interface TaskAssignment {
  id: string;
  task_id: string;
  user_id: string;
  assigned_by: string | null;
  created_at: string;
}

export interface AssignedTask extends TrainingTask {
  assigned_at: string;
  completed: boolean;
}

export interface TrainingRecord {
  id: string;
  user_id: string;
  task_id: string | null;
  audio_path: string;
  duration_sec: number;
  created_at: string;
}

export interface Evaluation {
  id: string;
  record_id: string;
  admin_id: string;
  rating: number;
  comment: string;
  created_at: string;
}

export interface RecordWithExtras extends TrainingRecord {
  task_title?: string;
  evaluation?: Evaluation | null;
  member_name?: string;
}

export type TaskFormValues = {
  title: string;
  description: string;
  instrument: string;
  difficulty: string;
  exercise_type: string;
  bpm_start: number;
  bpm_target: number;
  min_duration_sec: number;
  task_type: TaskType;
  assigned_member_ids: string[];
};
