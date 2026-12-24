// Supabase Edge Function: create-member
// 管理员代注册成员 / 重置密码
// 手机号 → 伪邮箱（13800000000 → 13800000000@phone.local），底层 Email+Password，免短信
// 环境变量由 Dashboard 自动注入：SUPABASE_URL / SUPABASE_ANON_KEY / SUPABASE_SERVICE_ROLE_KEY
import { createClient } from 'npm:@supabase/supabase-js@2';

const PHONE_DOMAIN = 'phone.local';

const url = Deno.env.get('SUPABASE_URL');
const anonKey = Deno.env.get('SUPABASE_ANON_KEY');
const serviceKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');

const admin = createClient(url, serviceKey, {
  auth: { persistSession: false, autoRefreshToken: false },
});

function corsHeaders() {
  return {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
  };
}

function respond(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { ...corsHeaders(), 'Content-Type': 'application/json' },
  });
}

// 提取 11 位手机号数字
function phoneDigits(p) {
  const s = String(p || '').replace(/\D/g, '');
  return (s.startsWith('86') ? s.slice(2) : s).slice(-11);
}

function phoneToEmail(p) {
  const d = phoneDigits(p);
  return d ? d + '@' + PHONE_DOMAIN : '';
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: corsHeaders() });

  try {
    const authHeader = req.headers.get('Authorization');
    if (!authHeader) return respond({ ok: false, error: '未登录' }, 401);
    const token = authHeader.replace('Bearer ', '');

    // 1. 校验调用者身份
    const { data: userData, error: authErr } = await admin.auth.getUser(token);
    const user = userData && userData.user;
    if (authErr || !user) return respond({ ok: false, error: '登录已失效' }, 401);

    // 2. 校验调用者是否为管理员（用调用者 JWT 查自己的 role，走 RLS）
    const caller = createClient(url, anonKey, {
      auth: { persistSession: false, autoRefreshToken: false },
      global: { headers: { Authorization: 'Bearer ' + token } },
    });
    const { data: me } = await caller
      .from('profiles')
      .select('role')
      .eq('id', user.id)
      .maybeSingle();
    if (!me || me.role !== 'admin') return respond({ ok: false, error: '仅管理员可操作' }, 403);

    const body = await req.json();

    // 2.1 重置密码
    if (body.action === 'reset_password') {
      if (!body.user_id || !body.password || String(body.password).length < 6) {
        return respond({ ok: false, error: '用户与密码（至少6位）必填' });
      }
      const { error } = await admin.auth.admin.updateUserById(body.user_id, {
        password: String(body.password),
      });
      if (error) return respond({ ok: false, error: error.message });
      return respond({ ok: true });
    }

    // 2.2 删除成员（级联清理资料/记录/评价/分配 + 清理存储音频）
    if (body.action === 'delete_member') {
      if (!body.user_id) return respond({ ok: false, error: '用户必填' });
      const uid = String(body.user_id);
      try {
        const { data: files, error: listErr } = await admin.storage
          .from('audio')
          .list(uid + '/', { limit: 1000 });
        if (!listErr && files && files.length) {
          await admin.storage.from('audio').remove(files.map((f) => uid + '/' + f.name));
        }
      } catch (e) {
        // 存储清理失败不阻断账号删除
      }
      const { error } = await admin.auth.admin.deleteUser(uid);
      if (error) return respond({ ok: false, error: error.message });
      return respond({ ok: true });
    }

    // 2.3 创建成员
    const phone = body.phone;
    const full_name = body.full_name || '';
    const department = body.department || '';
    const instrument = body.instrument || '';
    const password = body.password;
    const digits = phoneDigits(phone);
    const email = phoneToEmail(digits);
    if (digits.length !== 11 || !password || String(password).length < 6) {
      return respond({ ok: false, error: '手机号（11位）与密码（至少6位）必填' });
    }

    const { data: created, error: createErr } = await admin.auth.admin.createUser({
      email,
      password: String(password),
      email_confirm: true,
      user_metadata: { phone: digits, full_name, department, instrument },
    });
    if (createErr) return respond({ ok: false, error: createErr.message });

    // 触发器会自动写 profiles，这里兜底（仅当触发器未生效时）
    const userId = created && (created.user ? created.user.id : created.id);
    if (userId) {
      const { error: upsertErr } = await admin.from('profiles').upsert(
        {
          id: userId,
          email,
          phone: digits,
          full_name,
          department,
          instrument,
          role: 'member',
        },
        { onConflict: 'id' },
      );
      if (upsertErr) return respond({ ok: false, error: upsertErr.message });
    }

    return respond({ ok: true, id: userId });
  } catch (e) {
    return respond({ ok: false, error: String(e) }, 500);
  }
});
