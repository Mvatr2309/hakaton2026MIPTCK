import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

DATA = '/Users/tagirminnakhmetov/Desktop/code/hakaton/'

# ============================================================
# 1. BASE: students_of_interest
# ============================================================
students = pd.read_csv(f'{DATA}students_of_interest.csv').rename(columns={'id': 'user_id'})
# current_sign_in_at, last_sign_in_at — ненужные поля (подтверждено документацией)

user_ids = students['user_id'].tolist()

df = students[['user_id', 'grade_id', 'timezone', 'Регион', 'Муниципалитет', 'Школа']].copy()

# ============================================================
# 2. COURSES_STATS — основная статистика по курсу
# ============================================================
cs = pd.read_csv(f'{DATA}courses_stats.csv')
cs = cs[cs['user_id'].isin(user_ids)]
cs_features = cs[['user_id', 'Всего просмотров уроков', 'Из них онлайн', 'Из них в записи',
                   'Решал задач', 'Всего задач', 'Набрал баллов', 'Всего баллов']].copy()
cs_features['pct_lessons_viewed'] = cs_features['Всего просмотров уроков'] / cs_features['Всего просмотров уроков'].max()
cs_features['pct_tasks_solved'] = cs_features['Решал задач'] / cs_features['Всего задач']
cs_features['pct_points_earned'] = cs_features['Набрал баллов'] / cs_features['Всего баллов']
cs_features['online_ratio'] = cs_features['Из них онлайн'] / cs_features['Всего просмотров уроков'].replace(0, np.nan)

df = df.merge(cs_features, on='user_id', how='left')

# ============================================================
# 3. USER_COURSES — WK points, state
# ============================================================
uc = pd.read_csv(f'{DATA}user_courses.csv')
uc['created_at'] = pd.to_datetime(uc['created_at'])
uc['updated_at'] = pd.to_datetime(uc['updated_at'])
uc['access_finished_at'] = pd.to_datetime(uc['access_finished_at'])
uc['days_on_course'] = (uc['updated_at'] - uc['created_at']).dt.days

uc_features = uc[['user_id', 'state', 'wk_points', 'wk_max_points',
                   'wk_max_viewable_lessons', 'wk_max_task_count',
                   'wk_solved_task_count', 'days_on_course']].copy()
uc_features['wk_points_pct'] = uc_features['wk_points'] / uc_features['wk_max_points'].replace(0, np.nan)
uc_features['wk_task_completion'] = uc_features['wk_solved_task_count'] / uc_features['wk_max_task_count'].replace(0, np.nan)

df = df.merge(uc_features, on='user_id', how='left')

# ============================================================
# 4. USER_LESSONS — агрегация по урокам
# ============================================================
ul = pd.read_csv(f'{DATA}user_lessons.csv')
ul_students = ul[ul['user_id'].isin(user_ids)].copy()

ul_agg = ul_students.groupby('user_id').agg(
    total_lessons=('lesson_id', 'count'),
    # passed — ненужное поле (подтверждено документацией), не используем
    lessons_video_visited=('video_visited', 'sum'),       # открыл ЗАПИСЬ вебинара
    lessons_translation_visited=('translation_visited', 'sum'),  # открыл ОНЛАЙН-трансляцию
    lessons_solved=('solved', 'sum'),
    total_solved_tasks_in_lessons=('solved_tasks_count', 'sum'),
).reset_index()
ul_agg['lesson_video_rate'] = ul_agg['lessons_video_visited'] / ul_agg['total_lessons'].replace(0, np.nan)
ul_agg['lesson_translation_rate'] = ul_agg['lessons_translation_visited'] / ul_agg['total_lessons'].replace(0, np.nan)

df = df.merge(ul_agg, on='user_id', how='left')

# ============================================================
# 5. USER_ACTIVITY_HISTORIES — пропускаем
# ============================================================
# В user_lessons.csv отсутствует оригинальный ID записи из БД (есть только Unnamed:0 = номер строки).
# User Lesson ID в activity_histories — это настоящий ID из БД (216044, 221447...), который не матчится.
# Также отсутствует таблица wk_users_courses_actions (описана в документации, но не выгружена).
# Нужно запросить у организаторов: оригинальный ID в user_lessons ИЛИ файл wk_users_courses_actions.

# ============================================================
# 6. USER_ANSWERS — ответы на задачи
# ============================================================
answers = pd.read_csv(f'{DATA}user_answers.csv')
answers['solved'] = answers['solved'].astype(str).str.strip().map({'True': 1, 'False': 0}).fillna(0).astype(int)
answers['skipped'] = answers['skipped'].astype(str).str.strip().map({'True': 1, 'False': 0}).fillna(0).astype(int)

ans_agg = answers.groupby('user_id').agg(
    total_answers=('task_id', 'count'),
    unique_tasks_attempted=('task_id', 'nunique'),
    answers_solved=('solved', 'sum'),
    answers_skipped=('skipped', 'sum'),
    avg_attempts=('attempts', 'mean'),
    avg_points=('points', 'mean'),
    total_points_answers=('points', 'sum'),
    # performance — ненужное поле (подтверждено документацией), не используем
    # type — ненужное поле (подтверждено документацией), не используем
).reset_index()
ans_agg['solve_rate'] = ans_agg['answers_solved'] / ans_agg['total_answers'].replace(0, np.nan)

# Распределение по типам ресурсов
ans_type = answers.groupby(['user_id', 'resource_type']).size().unstack(fill_value=0).reset_index()
ans_type.columns = ['user_id'] + [f'answers_{c}' for c in ans_type.columns[1:]]

df = df.merge(ans_agg, on='user_id', how='left')
df = df.merge(ans_type, on='user_id', how='left')

# ============================================================
# 7. USER_TRAININGS — тренировки
# ============================================================
ut = pd.read_csv(f'{DATA}user_trainings.csv')
ut_students = ut[ut['user_id'].isin(user_ids)].copy()

ut_agg = ut_students.groupby('user_id').agg(
    total_trainings=('training_id', 'count'),
    trainings_checked=('state', lambda x: (x == 'checked').sum()),
    avg_training_mark=('mark', 'mean'),
    max_training_mark=('mark', 'max'),
    total_training_points=('earned_points', 'sum'),
    avg_training_solved=('solved_tasks_count', 'mean'),
).reset_index()

df = df.merge(ut_agg, on='user_id', how='left')

# ============================================================
# 8. USER_AWARD_BADGES — бейджи
# ============================================================
badges = pd.read_csv(f'{DATA}user_award_badges.csv')
badge_ref = pd.read_csv(f'{DATA}award_badges.csv').rename(columns={'id': 'award_badge_id'})
badges_enriched = badges.merge(badge_ref[['award_badge_id', 'title', 'level']], on='award_badge_id', how='left')

badge_agg = badges_enriched.groupby('user_id').agg(
    total_badges=('award_badge_id', 'count'),
    max_badge_level=('level', 'max'),
    unique_badge_types=('title', 'nunique'),
).reset_index()

df = df.merge(badge_agg, on='user_id', how='left')

# ============================================================
# 9. USER_WATCHED_DEPTH — % просмотра занятий (wide → long → agg)
# ============================================================
wd = pd.read_csv(f'{DATA}user_watched_depth.csv')
wd_students = wd[wd['user_id'].isin(user_ids)].copy()

# Извлекаем колонки с % просмотра
pct_cols = [c for c in wd_students.columns if '% просмотра' in c]

if pct_cols:
    for c in pct_cols:
        wd_students[c] = pd.to_numeric(wd_students[c], errors='coerce')

    wd_students['avg_watch_depth'] = wd_students[pct_cols].mean(axis=1)
    wd_students['max_watch_depth'] = wd_students[pct_cols].max(axis=1)
    wd_students['min_watch_depth'] = wd_students[pct_cols].min(axis=1)
    wd_students['lessons_watched_any'] = wd_students[pct_cols].notna().sum(axis=1)
    wd_students['lessons_fully_watched'] = (wd_students[pct_cols] >= 90).sum(axis=1)

    df = df.merge(wd_students[['user_id', 'avg_watch_depth', 'max_watch_depth',
                                'min_watch_depth', 'lessons_watched_any', 'lessons_fully_watched']],
                  on='user_id', how='left')

# ============================================================
# 10. MEDIA_VIEW_SESSIONS — медиа-сессии
# ============================================================
media = pd.read_csv(f'{DATA}media_view_sessions.csv')
media['viewer_id'] = media['viewer_id'].astype(str).str.replace(',', '').astype(int)
media['resource_id'] = media['resource_id'].astype(str).str.replace(',', '').astype(int)
media_students = media[media['viewer_id'].isin(user_ids)].copy()

media_students['started_at'] = pd.to_datetime(media_students['started_at'], format='mixed', dayfirst=True)
media_students['watch_pct'] = media_students['viewed_segments_count'] / media_students['segments_total'].replace(0, np.nan)

media_agg = media_students.groupby('viewer_id').agg(
    total_media_sessions=('resource_id', 'count'),
    unique_resources_watched=('resource_id', 'nunique'),
    avg_segments_watched=('viewed_segments_count', 'mean'),
    avg_media_watch_pct=('watch_pct', 'mean'),
    total_segments_watched=('viewed_segments_count', 'sum'),
).reset_index().rename(columns={'viewer_id': 'user_id'})

# Сессии по типу контента: Lesson = предзаписанное видео, Group = онлайн-вебинар
media_type = media_students.groupby(['viewer_id', 'resource_type']).size().unstack(fill_value=0).reset_index()
media_type.columns = ['user_id'] + [f'media_{c}' for c in media_type.columns[1:]]

# Сессии по виду медиа: kinescope / ulms_vod / ulms_live
media_kind = media_students.groupby(['viewer_id', 'kind']).size().unstack(fill_value=0).reset_index()
media_kind.columns = ['user_id'] + [f'media_kind_{c}' for c in media_kind.columns[1:]]

df = df.merge(media_agg, on='user_id', how='left')
df = df.merge(media_type, on='user_id', how='left')
df = df.merge(media_kind, on='user_id', how='left')

# ============================================================
# 11. USER_SCHOOLCLASS_HISTORIES — смена классов
# ============================================================
sch = pd.read_csv(f'{DATA}user_schoolclass_histories.csv')
sch_students = sch[sch['user_id'].isin(user_ids)]
sch_agg = sch_students.groupby('user_id').agg(
    class_changes=('school_class_id', 'count'),
).reset_index()

df = df.merge(sch_agg, on='user_id', how='left')

# ============================================================
# TEMPORAL FEATURES
# ============================================================
# current_sign_in_at, last_sign_in_at — ненужные поля, не используем для temporal features

# Первый и последний ответ
answers_time = answers.copy()
answers_time['created_at'] = pd.to_datetime(answers_time['created_at'])
ans_time_agg = answers_time.groupby('user_id').agg(
    first_answer_date=('created_at', 'min'),
    last_answer_date=('created_at', 'max'),
).reset_index()
ans_time_agg['answer_activity_span_days'] = (ans_time_agg['last_answer_date'] - ans_time_agg['first_answer_date']).dt.days
df = df.merge(ans_time_agg[['user_id', 'answer_activity_span_days']], on='user_id', how='left')

# Первая и последняя медиа-сессия
if len(media_students) > 0:
    media_time_agg = media_students.groupby('viewer_id').agg(
        first_media_date=('started_at', 'min'),
        last_media_date=('started_at', 'max'),
    ).reset_index().rename(columns={'viewer_id': 'user_id'})
    media_time_agg['media_activity_span_days'] = (media_time_agg['last_media_date'] - media_time_agg['first_media_date']).dt.days
    df = df.merge(media_time_agg[['user_id', 'media_activity_span_days']], on='user_id', how='left')

# ============================================================
# CLEANUP
# ============================================================
# Drop datetime columns (not useful for clustering, info extracted above)
date_cols = df.select_dtypes(include=['datetimetz', 'datetime64']).columns.tolist()
df = df.drop(columns=date_cols, errors='ignore')

# Drop constant columns (same value for all students)
constant_cols = [c for c in df.select_dtypes(include=[np.number]).columns
                 if df[c].nunique() <= 1 and c != 'user_id']
# Also drop string constants
constant_str = [c for c in df.select_dtypes(include=['object']).columns
                if df[c].nunique() <= 1]
df = df.drop(columns=constant_cols + constant_str, errors='ignore')

# Drop Unnamed columns if any
unnamed = [c for c in df.columns if 'Unnamed' in str(c)]
df = df.drop(columns=unnamed, errors='ignore')

# Fill NaN in numeric columns with 0 where it makes sense (counts, totals)
fill_zero_cols = [c for c in df.columns if any(kw in c.lower() for kw in
                  ['total_', 'count', 'lessons_', 'badges', 'trainings', 'media_', 'class_changes',
                   'answers_', 'span_days'])]
for c in fill_zero_cols:
    if c in df.columns:
        df[c] = df[c].fillna(0)

# ============================================================
# SAVE
# ============================================================
df.to_csv(f'{DATA}student_profiles.csv', index=False)

print(f"Dataset shape: {df.shape}")
print(f"\nColumns ({len(df.columns)}):")
for i, c in enumerate(df.columns):
    print(f"  {i+1:2d}. {c:40s} | dtype={df[c].dtype} | nulls={df[c].isna().sum()} | nunique={df[c].nunique()}")

print(f"\nConstant columns removed: {constant_cols}")
print(f"\nSample (first 2 rows):")
print(df.head(2).T.to_string())
