# storage.py — загрузка и сохранение данных приложения (формат JSON)
import json
import os

# Файлы данных лежат рядом с программой, а не в текущем каталоге запуска
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
QUESTIONS_FILE = os.path.join(BASE_DIR, "questions.json")
RESULTS_FILE = os.path.join(BASE_DIR, "results.json")

OPTIONS_COUNT = 4        # число вариантов ответа в вопросе
PERCENT_MAX = 100.0      # максимальное значение процента
RESULT_KEYS = ("номер", "фио", "дата", "верных", "всего", "процент", "оценка")


def load_json(path, default):
    """Читает JSON; при отсутствии или повреждении файла возвращает default."""
    try:
        # utf-8-sig допускает метку BOM, которую ставит Блокнот Windows
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return default


def save_json(path, data):
    """Атомарная запись через временный файл; отказ записи не роняет код."""
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError as err:
        print("Ошибка записи файла %s: %s" % (os.path.basename(path), err))
        try:
            os.remove(tmp)   # не оставляем временный файл после сбоя
        except OSError:
            pass
        return False


def valid_question(q):
    """Проверка вопроса: текст, 4 непустых варианта, номер верного 1–4."""
    return (isinstance(q, dict)
            and isinstance(q.get("вопрос"), str)
            and bool(q["вопрос"].strip())
            and isinstance(q.get("варианты"), list)
            and len(q["варианты"]) == OPTIONS_COUNT
            and all(isinstance(v, str) and v.strip()
                    for v in q["варианты"])
            and isinstance(q.get("правильный"), int)
            and not isinstance(q["правильный"], bool)  # True не считаем числом
            and 1 <= q["правильный"] <= OPTIONS_COUNT)


def load_questions():
    """Загружает банк; повреждённые и дублирующиеся вопросы пропускаются."""
    raw = load_json(QUESTIONS_FILE, None)
    if not isinstance(raw, list):
        print("Ошибка: файл %s не найден или повреждён, тест недоступен."
              % os.path.basename(QUESTIONS_FILE))
        return []
    bank, seen = [], set()
    for i, q in enumerate(raw, 1):
        if not valid_question(q):
            print("Предупреждение: вопрос №%d повреждён и пропущен." % i)
            continue
        # Дедупликация по тексту вопроса: повторы в сеансе недопустимы
        key = q["вопрос"].strip().lower()
        if key in seen:
            print("Предупреждение: вопрос №%d дублируется и пропущен." % i)
            continue
        seen.add(key)
        bank.append(q)
    return bank


def valid_result(r):
    """Проверка записи ведомости: поля, типы и допустимость значений."""
    return (isinstance(r, dict)
            and all(k in r for k in RESULT_KEYS)
            and isinstance(r["номер"], int)
            and not isinstance(r["номер"], bool)
            and isinstance(r["фио"], str)
            and isinstance(r["дата"], str)
            and isinstance(r["верных"], int)
            and isinstance(r["всего"], int)
            and not isinstance(r["верных"], bool)
            and not isinstance(r["всего"], bool)
            and isinstance(r["процент"], (int, float))
            and not isinstance(r["процент"], bool)
            and isinstance(r["оценка"], str)
            and 0 <= r["верных"] <= r["всего"]
            and 0 <= r["процент"] <= PERCENT_MAX)


def load_results():
    """Загружает ведомость; о повреждённых данных сообщает явно."""
    raw = load_json(RESULTS_FILE, None)
    if raw is None:
        return []                      # файла нет — пустая ведомость
    if not isinstance(raw, list):
        print("Предупреждение: файл ведомости повреждён, ведомость пуста.")
        return []
    good = [r for r in raw if valid_result(r)]
    skipped = len(raw) - len(good)
    if skipped:
        print("Предупреждение: пропущено повреждённых записей: %d."
              % skipped)
    return good


def save_results(results):
    """Сохраняет ведомость результатов."""
    return save_json(RESULTS_FILE, results)