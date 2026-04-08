# CLI reference: `scripts/vocab_db.py`

Все команды принимают опционально `--db /путь/к/файлу.sqlite` (по умолчанию `data/dutch_words.sqlite` в корне репозитория).

| Команда | Описание |
|---------|----------|
| `init` | Создать файл БД и таблицы |
| `import-batch --file f.json` | Импорт JSON с полями `batch_id` и `words[]` |
| `import-batch --stdin` | То же из stdin |
| `review --count 10` | 10 случайных слов с переводом и примерами |
| `review --mode quiz` | Только голландская сторона (без перевода) |
| `review --seed 42` | Воспроизводимый набор (для отладки) |
| `stats` | Счётчики по частям речи |

Пример:

```bash
cd /path/to/dutch-skill
python scripts/vocab_db.py init
python scripts/vocab_db.py stats
```
