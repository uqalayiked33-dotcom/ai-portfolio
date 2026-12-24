import { useCallback, useEffect } from 'react';
import { supabase } from '@/lib/supabase';
import { useAuthStore } from '@/store/auth';
import type { Profile } from '@/types/db';
import { phoneToEmail, safeError } from '@/lib/utils';

export function useAuth() {
  const session = useAuthStore((s) => s.session);
  const profile = useAuthStore((s) => s.profile);
  const initialized = useAuthStore((s) => s.initialized);

  const loadProfile = useCallback(async (userId: string) => {
    const { data, error } = await supabase
      .from('profiles')
      .select('*')
      .eq('id', userId)
      .maybeSingle();
    if (error) {
      console.warn('loadProfile error', error.message);
      return;
    }
    if (data) {
      useAuthStore.getState().setProfile(data as Profile);
    } else {
      const user = useAuthStore.getState().session?.user;
      if (user) {
        const { error: insErr } = await supabase
          .from('profiles')
          .upsert({
            id: user.id,
            email: user.email ?? '',
            full_name: (user.user_metadata.full_name as string) ?? '',
            department: (user.user_metadata.department as string) ?? '',
            instrument: (user.user_metadata.instrument as string) ?? '',
            role: 'member',
          });
        if (insErr) console.warn('profile upsert error', insErr.message);
        const { data: p } = await supabase
          .from('profiles')
          .select('*')
          .eq('id', userId)
          .maybeSingle();
        if (p) useAuthStore.getState().setProfile(p as Profile);
      }
    }
  }, []);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      useAuthStore.getState().setSession(data.session);
      useAuthStore.getState().setInitialized(true);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_e, sess) => {
      useAuthStore.getState().setSession(sess);
    });
    return () => {
      sub.subscription.unsubscribe();
    };
  }, []);

  useEffect(() => {
    if (session?.user) {
      loadProfile(session.user.id);
    } else {
      useAuthStore.getState().setProfile(null);
    }
  }, [session?.user?.id, loadProfile, session?.user]);

  const refreshProfile = useCallback(() => {
    const id = useAuthStore.getState().session?.user?.id;
    if (id) loadProfile(id);
  }, [loadProfile]);

  const signIn = useCallback(async (phone: string, password: string) => {
    const { error } = await supabase.auth.signInWithPassword({
      email: phoneToEmail(phone),
      password,
    });
    if (error) throw new Error(safeError(error));
  }, []);

  const signOut = useCallback(async () => {
    await supabase.auth.signOut();
    useAuthStore.getState().setProfile(null);
  }, []);

  const updateProfile = useCallback(
    async (patch: Partial<Pick<Profile, 'full_name' | 'department' | 'instrument'>>) => {
      const id = useAuthStore.getState().session?.user?.id;
      if (!id) throw new Error('未登录');
      const { error } = await supabase.from('profiles').update(patch).eq('id', id);
      if (error) throw new Error(safeError(error));
      await loadProfile(id);
    },
    [loadProfile],
  );

  return { session, profile, initialized, signIn, signOut, updateProfile, refreshProfile };
}
