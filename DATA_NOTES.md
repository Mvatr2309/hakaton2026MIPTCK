# Data Notes: сборка датасета student_profiles.csv

> Описания полей основаны на официальном документе "Хакатон Цифриум: пояснения по датасету [Кейс ADA]"

---

## Что мы сделали

У нас было 14 отдельных CSV-файлов с платформы Foxford (LMS). Мы собрали всё в одну таблицу `student_profiles.csv`, где каждая строка — один студент, а столбцы — все его метрики поведения. 10 студентов, ~62 колонки.

### Какие файлы использовали

**students_of_interest.csv** — список 10 студентов. Взяли: ID студента, `grade_id` (класс), часовой пояс, регион, школу. Колонки `current_sign_in_at` и `last_sign_in_at` не используем — в документации отмечены как **ненужные поля**.

**courses_stats.csv** — готовая сводка по курсу. Всего 9074 человека, отфильтровали наших 10. Взяли: просмотры уроков (онлайн/запись), задачи, баллы.

**user_courses.csv** — запись студента на курс. Взяли: `wk_points` (баллы внутри курса), `wk_solved_task_count` (решённые задания), даты для расчёта `days_on_course`.

**user_lessons.csv** — каждая строка это визит студента на урок. Сгруппировали по студенту. Взяли: `video_visited` (открыл ли запись вебинара), `translation_visited` (открыл ли онлайн-трансляцию), `solved` (решены ли все задания из урока), `solved_tasks_count`. Поле `passed` не используем — **ненужное поле**.

**user_answers.csv** — ответы на задачи. Взяли: `solved`, `skipped`, `attempts`, `points`. Разбили по `resource_type`: Homework (задачи внутри вебинара), Lesson (задачи после вебинара/видеоролика), Training (задачи в тестировании). Поля `performance` и `type` не используем — **ненужные поля**. Поле `wk_partial_answer`: True = ответ дан частично, False = полностью.

**user_trainings.csv** — тренировки. Типы: LessonTraining (в рамках курса), RegularTraining (независимый), OlympiadTraining (олимпиада). Взяли: количество, оценки, баллы.

**user_award_badges.csv + award_badges.csv** — бейджи. Типы: "Я решаю" (5 уровней) и "Олимпиадник". `quota` — что нужно сделать для получения (например, решить 100 задач).

**user_watched_depth.csv** — процент просмотра по занятиям.

**media_view_sessions.csv** — сессии просмотра. `resource_type`: Lesson = предзаписанное видео, Group = онлайн-вебинар. `kind`: kinescope = предзаписанное видео на платформе Кинескоп, ulms_vod = запись трансляции внутри LMS, ulms_live = живая трансляция. Поле `segment_size` — **ненужное поле**.

**user_schoolclass_histories.csv** — история нахождения в классе/кружке.

### Какие файлы НЕ использовали

**user_activity_histories.csv** — история действий (visit_video, show_conspect, visit_translation). По документации, `user_lesson_id` — это ID записи из `user_lessons`. Но в `user_lessons.csv` оригинальный ID из БД отсутствует (есть только `Unnamed: 0` = порядковый номер строки 0-842). В activity значения `User Lesson ID` = 216044, 221447... — совсем другая шкала. Связь невозможна без оригинального ID.

**wk_users_courses_actions** — описана в документации (активность пользователей на курсах, содержит `users_course_id`, `action`, `lesson_id`, `created_at`), но **отсутствует в выгрузке**. Через неё можно было бы связать действия со студентами в обход activity_histories.

**trainings.csv** — справочник тренировок. `training_id` из `user_trainings` (2355, 2357...) не матчится с `Unnamed: 0` (0-6) в справочнике.

**videos_watched_stats.csv** — статистика по урокам без `user_id`.

### Что чистили

- **viewer_id и resource_id** в media_view_sessions хранились с разделителями тысяч ("671,753") — убрали запятые
- **solved/skipped** в user_answers были строками "True"/"False" с NaN — конвертировали в 0/1
- **Даты** из user_courses и user_answers преобразовали в числовые фичи (days_on_course, answer_activity_span_days)
- **Константные колонки** удалили (Всего задач=216, Всего баллов=224, state="active", wk_max_points=56 и др.)
- **NaN** в счётчиках заполнили нулями

---

## Описание каждого столбца

### Кто этот студент

**user_id** — уникальный номер студента на платформе Foxford.

**grade_id** — класс пользователя (ссылается на таблицу grades). 3006 у 8 студентов, 3009 у 2.

**timezone** — часовой пояс студента.

**Регион, Муниципалитет, Школа** — география. Школа анонимизирована.

### Статистика по курсу (courses_stats)

**Всего просмотров уроков** — сколько раз студент открывал уроки, включая повторные.

**Из них онлайн** — сколько раз был на живом вебинаре. У большинства = 0.

**Из них в записи** — сколько просмотров в записи.

**Решал задач** — к скольким задачам приступил. Максимум 216.

**Набрал баллов** — суммарный балл. Максимум 224.

**pct_lessons_viewed** — просмотры / максимум среди 10 студентов. Относительная вовлечённость.

**pct_tasks_solved** — Решал задач / 216. Доля задач, к которым приступил.

**pct_points_earned** — Набрал баллов / 224. Главный показатель успеваемости.

**online_ratio** — Из них онлайн / Всего просмотров. Доля живых вебинаров.

### WK-метрики (user_courses)

**wk_points** — сколько баллов внутри курса набрал пользователь.

**wk_solved_task_count** — количество решённых заданий.

**days_on_course** — дней между записью на курс и последним обновлением.

**wk_points_pct** — wk_points / wk_max_points. Доля от максимума.

**wk_task_completion** — wk_solved_task_count / wk_max_task_count.

### Уроки (user_lessons)

**total_lessons** — количество визитов на уроки (не уникальных уроков, а именно визитов).

**lessons_video_visited** — в скольких визитах студент открыл **запись вебинара**.

**lessons_translation_visited** — в скольких визитах студент открыл **онлайн-трансляцию вебинара** (не текстовый конспект, как мы думали раньше).

**lessons_solved** — в скольких визитах решены все задания из урока.

**total_solved_tasks_in_lessons** — суммарное количество решённых заданий по всем урокам.

**lesson_video_rate** — lessons_video_visited / total_lessons. Как часто смотрит записи.

**lesson_translation_rate** — lessons_translation_visited / total_lessons. Как часто смотрит трансляции.

### Ответы на задачи (user_answers)

**total_answers** — сколько всего ответов дал студент.

**unique_tasks_attempted** — на сколько разных задач отвечал.

**answers_solved** — сколько решил правильно.

**avg_attempts** — среднее число попыток на задачу.

**avg_points** — средний балл за ответ.

**total_points_answers** — суммарные баллы за все ответы.

**solve_rate** — answers_solved / total_answers.

**answers_Homework** — ответы на задачи внутри вебинара (онлайн или в записи).

**answers_Lesson** — ответы на задачи в занятии после вебинара/видеоролика.

**answers_Training** — ответы на задачи в тестировании.

### Тренировки (user_trainings)

**total_trainings** — сколько тренировок начал.

**trainings_checked** — сколько проверены (state = checked).

**avg_training_mark** — средняя оценка.

**max_training_mark** — лучшая оценка.

**total_training_points** — суммарные баллы (earned_points).

**avg_training_solved** — среднее количество решённых заданий в тренировке.

### Бейджи (user_award_badges + award_badges)

**total_badges** — сколько бейджей получил.

**max_badge_level** — максимальный уровень. "Я решаю": уровень 1 = решить 1 задачу, уровень 5 = 500 задач.

### Глубина просмотра (user_watched_depth)

**avg_watch_depth** — средний % просмотра по занятиям. Значения 0.02-0.06 — подозрительно малы.

**max_watch_depth** — максимальный %.

**min_watch_depth** — минимальный %.

**lessons_watched_any** — для скольких из 21 занятий есть данные.

### Медиа-сессии (media_view_sessions)

**total_media_sessions** — общее число сессий. Одна сессия = одно нажатие play.

**unique_resources_watched** — сколько разных видео/вебинаров начал смотреть.

**avg_segments_watched** — среднее число 60-секундных сегментов за сессию.

**avg_media_watch_pct** — средний % видео за сессию (viewed_segments / segments_total).

**total_segments_watched** — суммарное число сегментов. Общее время ≈ total * 60 сек.

**media_Group** — сессии онлайн-вебинаров.

**media_Lesson** — сессии предзаписанного видео.

**media_kind_kinescope** — просмотр предзаписанного видео на платформе Кинескоп.

**media_kind_ulms_vod** — просмотр записи трансляции внутри LMS.

**media_kind_ulms_live** — просмотр живой трансляции внутри LMS.

### Прочее

**class_changes** — количество записей в истории классов/кружков.

**answer_activity_span_days** — дней между первым и последним ответом.

**media_activity_span_days** — дней между первой и последней медиа-сессией.

---

## Что убрали (ненужные поля по документации)

| Поле | Таблица | Причина |
|------|---------|---------|
| `performance` | user_answers | ненужное поле |
| `type` | user_answers | ненужное поле |
| `passed` | user_lessons | ненужное поле |
| `current_sign_in_at` | users | ненужное поле |
| `last_sign_in_at` | users | ненужное поле |
| `segment_size` | media_view_sessions | ненужное поле |
| `name`, `evaluator_class` | award_badges | ненужные поля |

---

## Обнаруженные проблемы

### Проблема 1: user_activity_histories не связывается

В документации сказано: *"на user_id выходить через user_lesson_id"*. То есть `user_lesson_id` в activity — это ID записи из `user_lessons`. Но в `user_lessons.csv` оригинальный ID отсутствует. Вместо него `Unnamed: 0` = 0,1,2... (порядковый номер строки). В activity значения User Lesson ID = 216044, 221447 — совсем другая шкала. Join даёт мусор (записи 2020 года вместо 2025).

### Проблема 2: отсутствует таблица wk_users_courses_actions

Описана в документации: активность пользователей на курсах с полями `users_course_id`, `action` (0-5: start_training, user_answer, visit_translation, visit_video, visit_preparation_material, scratch_playground_visited), `lesson_id`, `created_at`. Этой таблицы нет в выгрузке. Она могла бы заменить activity_histories, так как связывается через `users_course_id` → `user_courses` → `user_id`.

### Проблема 3: trainings.csv не матчится

`training_id` в user_trainings = 2355, 2357... `Unnamed: 0` в trainings.csv = 0-6. Нет колонки id.

### Проблема 4: всего 10 студентов

Кластеризация на 10 точках нестабильна. В courses_stats есть 9074.

---

## Оставшиеся пропуски (NaN)

- `avg_watch_depth`, `max_watch_depth`, `min_watch_depth` — 5 из 10 (нет данных в user_watched_depth)
- `avg_training_mark`, `max_training_mark`, `avg_training_solved` — 2 из 10 (не проходили тренировки)
- `unique_resources_watched`, `avg_segments_watched` — 2 из 10 (нет медиа-сессий)

---

## Вопросы к организаторам

1. **Можно ли получить оригинальный ID записи в `user_lessons.csv`?** Без него невозможно связать `user_activity_histories` со студентами.

2. **Можно ли получить файл `wk_users_courses_actions`?** Он описан в документации, но отсутствует в выгрузке. Через него можно связать действия со студентами через `users_course_id`.

3. **Как связать `trainings.csv` с `user_trainings`?** training_id (2355) не матчится с Unnamed:0 (0-6).

4. **Почему `user_watched_depth` есть у 5 студентов, а `media_view_sessions` у 8?**

5. **Почему `avg_watch_depth` = 2-6%?** Это реальные значения или шкала не в процентах?

6. **10 студентов — пилот или финал?** Нужно ли масштабировать на 9074?

---

## Файлы проекта

| Файл | Описание |
|------|----------|
| `build_dataset.py` | Скрипт сборки датасета |
| `pipeline.ipynb` | Jupyter-ноутбук с пошаговым пайплайном |
| `student_profiles.csv` | Итоговый датасет: 10 x 62 |
| `EDA_report.md` | Первичный EDA по всем 14 таблицам |
| `DATA_NOTES.md` | Этот документ |
| `Хакатон_Цифриум_пояснения_по_датасету_Кейс_ADA.pdf` | Официальная документация от организаторов |
