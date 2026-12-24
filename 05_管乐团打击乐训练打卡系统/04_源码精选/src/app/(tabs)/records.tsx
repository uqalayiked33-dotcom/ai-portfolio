import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useMembers } from '@/hooks/useRecords';
import { fetchRecordsWithExtras } from '@/hooks/useRecords';
import { colors, font, spacing } from '@/theme';
import { formatDurationCn, formatTime, localDateStrFromIso } from '@/lib/utils';
import type { RecordWithExtras } from '@/types/db';
import { AppText, Card, EmptyState, LoadingView } from '@/components/ui';
import { MemberPicker } from '@/components/MemberPicker';
import { RecordDetailModal } from '@/components/RecordDetailModal';
import { EvaluationModal } from '@/components/EvaluationModal';
import { supabase } from '@/lib/supabase';

export default function RecordsScreen() {
  const { members, loading: membersLoading } = useMembers();
  const [memberId, setMemberId] = useState<string | null>(null);
  const [records, setRecords] = useState<RecordWithExtras[]>([]);
  const [loading, setLoading] = useState(false);
  const [detail, setDetail] = useState<RecordWithExtras | null>(null);
  const [evalRecord, setEvalRecord] = useState<RecordWithExtras | null>(null);

  const load = useCallback(async (id: string) => {
    setLoading(true);
    const rows = await fetchRecordsWithExtras(id);
    setRecords(rows);
    setLoading(false);
  }, []);

  useEffect(() => {
    if (members.length > 0 && !memberId) {
      setMemberId(members[0].id);
      load(members[0].id);
    }
  }, [members, memberId, load]);

  const onMemberSelect = (id: string) => {
    setMemberId(id);
    setDetail(null);
    load(id);
  };

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <AppText type="title" bold>训练记录</AppText>

        {membersLoading ? (
          <LoadingView />
        ) : (
          <MemberPicker members={members} selectedId={memberId} onSelect={onMemberSelect} />
        )}

        {loading ? (
          <LoadingView label="加载训练记录…" />
        ) : records.length === 0 ? (
          <EmptyState icon="🎧" title="暂无训练记录" hint="该成员还没有上传过练习音频" />
        ) : (
          records.map((r) => (
            <Pressable key={r.id} onPress={() => setDetail(r)}>
              <Card style={styles.recRow}>
                <View style={{ flex: 1 }}>
                  <AppText type="body" bold numberOfLines={1}>{r.task_title ?? '练习'}</AppText>
                  <AppText type="tiny" color={colors.textSecondary}>
                    {localDateStrFromIso(r.created_at)} {formatTime(r.created_at)} · {formatDurationCn(r.duration_sec)}
                  </AppText>
                  {r.evaluation ? (
                    <Text style={styles.stars}>{'★'.repeat(r.evaluation.rating)}<Text style={styles.starsOff}>{'★'.repeat(5 - r.evaluation.rating)}</Text></Text>
                  ) : (
                    <Text style={styles.noEval}>未评价</Text>
                  )}
                </View>
                <Text style={styles.playHint}>▶</Text>
              </Card>
            </Pressable>
          ))
        )}
      </ScrollView>

      <RecordDetailModal
        record={detail}
        visible={!!detail}
        memberName={memberNameOf(members, memberId)}
        onClose={() => setDetail(null)}
        onEvaluate={(rec) => setEvalRecord(rec)}
      />

      <EvaluationModal
        recordId={evalRecord?.id ?? ''}
        existing={evalRecord?.evaluation ?? null}
        visible={!!evalRecord}
        onClose={() => setEvalRecord(null)}
        onSaved={() => {
          const rec = evalRecord;
          setEvalRecord(null);
          setDetail(null);
          if (rec) patchEvaluation(rec.id, setRecords);
        }}
      />
    </View>
  );
}

function memberNameOf(
  members: { id: string; full_name: string; email: string }[],
  id: string | null,
): string | undefined {
  const m = members.find((x) => x.id === id);
  return m ? m.full_name || m.email : undefined;
}

async function patchEvaluation(
  recordId: string,
  setRecords: React.Dispatch<React.SetStateAction<RecordWithExtras[]>>,
) {
  const { data } = await supabase.from('evaluations').select('*').eq('record_id', recordId).maybeSingle();
  if (data) {
    setRecords((prev) => prev.map((r) => (r.id === recordId ? { ...r, evaluation: data as any } : r)));
  }
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xxl },
  recRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  stars: { color: '#F5B301', fontSize: 13, fontWeight: '700' },
  starsOff: { color: colors.border },
  noEval: { fontSize: font.tiny, color: colors.textSecondary },
  playHint: { color: colors.primary, fontSize: 16, fontWeight: '700' },
});
