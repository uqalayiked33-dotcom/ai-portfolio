import { createClient } from '@supabase/supabase-js';
import AsyncStorage from '@react-native-async-storage/async-storage';

// Supabase 公开配置（publishable key 设计上即客户端公开值，可内嵌）
// 优先取构建/更新时注入的环境变量，缺失时用内置兜底，避免“未配置”页
const PUBLIC_SUPABASE_URL = 'https://jpcbijoqqqojkzipfcyv.supabase.co';
const PUBLIC_SUPABASE_ANON_KEY = 'sb_publishable_hx57mgm-bIchMEBjAgo6lw_hJkqb_yN';

const envUrl = process.env.EXPO_PUBLIC_SUPABASE_URL;
const envKey = process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY;

export const supabaseUrl =
  envUrl && envUrl.startsWith('http') ? envUrl : PUBLIC_SUPABASE_URL;
export const supabaseAnonKey =
  envKey && envKey.length > 20 ? envKey : PUBLIC_SUPABASE_ANON_KEY;

export const isSupabaseConfigured = true;

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    storage: AsyncStorage,
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: false,
    flowType: 'pkce',
  },
});
