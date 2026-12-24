import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Calendar, DateData, LocaleConfig } from 'react-native-calendars';
import { useAuth } from '@/hooks/useAuth';
import { useMembers } from '@/hooks/useRecords';
import { fetchRecordsWithExtras } from '@/hooks/useRecords';
import { colors, font, radius, spacing } from '@/theme';
import {
  calculateStreak,
  formatDurationCn,
  formatTime,
  localDateStrFromIso,
  monthRange,
  nowDateStr,
  toDateStr,
} from '@/lib/utils';
import type { RecordWithExtras } from '@/types/db';
import { AppText, Card, EmptyState, LoadingView, Tag } from '@/components/ui';
import { MemberPicker } from '@/components/MemberPicker';
import { RecordDetailModal } from '@/components/RecordDetailModal';
import { EvaluationModal } from '@/components/EvaluationModal';
import { supabase } from '@/lib/supabase';

LocaleConfig.locales.zh = {
  monthNames: ['一月', '二月', '三月', '四月', '五月', '六月', '七月', '八月', '九月', '十月', '十一月', '十二月'],
  monthNamesShort: ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
  dayNames: ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'],
  dayNamesShort: ['日', '一', '二', '三', '四', '五', '六'],
  today: '今天',
};
LocaleConfig.defaultLocale = 'zh';

export default function CalendarScreen() {
  const { profile } = useAuth();
  const { members } = useMembers();
  const isAdmin = profile?.role === 'admin';

  const today = nowDateStr();
  const [viewUserId, setViewUserId] = useState<string | null>(profile?.id ?? null);
  const [month, setMonth] = useState<Date>(new Date());
  const [selected, setSelected] = useState<string>(today);
  const [records, setRecords] = useState<RecordWithExtras[]>([]);
  const [loading, setLoading] = useState(true);
  const [detail, setDetail] = useState<RecordWithExtras | null>(null);
  const [evalRecord, setEvalRecord] = useState<RecordWithExtras | null>(null);

  const load = useCallback(async (userId: string, monthDate: Date) => {
    setLoading(true);
    const range = monthRange(monthDate);
    const rows = await fetchRecordsWithExtras(userId, range.start, range.end);
    setRecords(rows);
    setLoading(false);
  }, []);

  useEffect(() => {
    if (profile?.id) setViewUserId((prev) => prev ?? profile.id);
  }, [profile?.id]);

  useEffect(() => {
    if (isAdmin && members.length > 0 && viewUserId === profile?.id) {
      setViewUserId(members[0].id);
    }
  }, [isAdmin, members, viewUserId, profile?.id]);

  useEffect(() => {
    if (viewUserId) load(viewUserId, month);
  }, [viewUserId, month, load]);

  const markedDates: Record<string, any> = {};
  records.forEach((r) => {
    const d = localDateStrFromIso(r.created_at);
    if (!markedDates[d]) {
      markedDates[d] = { marked: true, dotColor: colors.primary };
    }
  });
  if (selected && markedDates[selected]) {
    markedDates[selected].selected = true;
    markedDates[selected].selectedColor = colors.primary;
  } else if (selected) {
    markedDates[selected] = { selected: true, selectedColor: colors.primaryLight };
  }

  const selectedRecords = records.filter(
    (r) => localDateStrFromIso(r.created_at) === selected,
  );

  const allDates = records.map((r) => localDateStrFromIso(r.created_at));
  const streak = calculateStreak(allDates);

  const onMonthChange = (d: DateData) => {
    setMonth(new Date(d.year, d.month - 1, 1));
  };

  const refreshCurrent = () => {
    if (viewUserId) load(viewUserId, month);
    if (detail?.id && evalRecord?.id === detail.id) setDetail(null);
  };

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <AppText type="title" bold>{isAdmin ? '成员打卡日历' : '我的打卡日历'}</AppText>

        {isAdmin ? (
          <MemberPicker
            members={members}
            selectedId={viewUserId}
            onSelect={(id) => setViewUserId(id)}
          />
        ) : null}

        <Card style={styles.streakCard}>
          <Text style={styles.streakValue}>🔥 {streak} 天</Text>
          <AppText type="tiny" color={colors.textSecondary}>连续训练天数</AppText>
        </Card>

        <Card style={{ padding: spacing.sm }}>
          <Calendar
            current={month.getFullYear() + '-' + String(month.getMonth() + 1).padStart(2, '0') + '-01'}
            onDayPress={(d) => setSelected(d.dateString)}
            onMonthChange={onMonthChange}
            markedDates={markedDates}
            theme={{
              todayTextColor: colors.primary,
              selectedDayBackgroundColor: colors.primary,
              arrowColor: colors.primary,
              textDayFontSize: 14,
              textMonthFontWeight: '700',
            }}
          />
        </Card>

        <View style={styles.sectionHead}>
          <AppText type="subtitle" bold>
            {selected} {selectedRecords.length > 0 ? `（${selectedRecords.length} 次打卡）` : ''}
          </AppText>
          {selected === today ? (
            <Tag
              label={selectedRecords.length > 0 ? '今日已打卡' : '今日未打卡'}
              color={selectedRecords.length > 0 ? '#D1FAE5' : '#FEF3C7'}
              textColor={selectedRecords.length > 0 ? colors.success : colors.accent}
            />
          ) : null}
        </View>

        {loading ? (
          <LoadingView />
        ) : selectedRecords.length === 0 ? (
          <EmptyState icon="📭" title="这一天没有打卡记录" hint="选一个练过的日期看看" />
        ) : (
          selectedRecords.map((r) => (
            <Pressable key={r.id} onPress={() => setDetail(r)}>
              <Card style={styles.recRow}>
                <View style={{ flex: 1 }}>
                  <AppText type="body" bold numberOfLines={1}>{r.task_title ?? '练习'}</AppText>
                  <AppText type="tiny" color={colors.textSecondary}>
                    {formatTime(r.created_at)} · {formatDurationCn(r.duration_sec)}
                    {r.evaluation ? ` · ${'★'.repeat(r.evaluation.rating)}` : ''}
                  </AppText>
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
        memberName={isAdmin ? viewUserFullName(members, viewUserId) : undefined}
        onClose={() => setDetail(null)}
        onEvaluate={isAdmin ? (rec) => setEvalRecord(rec) : undefined}
      />

      <EvaluationModal
        recordId={evalRecord?.id ?? ''}
        existing={evalRecord?.evaluation ?? null}
        visible={!!evalRecord}
        onClose={() => setEvalRecord(null)}
        onSaved={() => {
          const id = evalRecord?.id;
          setEvalRecord(null);
          setDetail(null);
          setTimeout(refreshCurrent, 300);
          if (id && viewUserId) fetchEvalAndPatch(id, viewUserId, month, setRecords);
        }}
      />
    </View>
  );
}

function viewUserFullName(
  members: { id: string; full_name: string; email: string }[],
  id: string | null,
): string | undefined {
  const m = members.find((x) => x.id === id);
  return m ? (m.full_name || m.email) : undefined;
}

async function fetchEvalAndPatch(
  recordId: string,
  userId: string,
  month: Date,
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
  streakCard: { alignItems: 'center' },
  streakValue: { fontSize: 28, fontWeight: '800', color: colors.accent },
  sectionHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: spacing.sm },
  recRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  playHint: { color: colors.primary, fontSize: 16, fontWeight: '700' },
});
