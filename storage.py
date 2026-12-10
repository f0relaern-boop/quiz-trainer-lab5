# storage.py — загрузка и сохранение данных приложения (формат JSON)
import json
import os

import quiz   # шкала и точность процента — единый источник правил

# Файлы данных лежат рядом с программой, а не в текущем каталоге запуска
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
QUESTIONS_FILE = os.path.join(BASE_DIR, "questions.json")
RESULTS_FILE = os.path.join(BASE_DIR, "results.json")

OPTIONS_COUNT = 4        # число вариантов ответа в вопросе
PERCENT_MAX = 100.0      # максимальное значение процента
PERCENT_TOL = 0.05       # допуск сверки: половина младшего разряда
RESULT_KEYS = ("номер", "фио", "дата", "верных", "всего", "процент", "оценка")
GRADES = ("отлично", "хорошо", "удовлетворительно", "неудовлетворительно")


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
    """Проверка записи: поля, типы, диапазоны и согласованность данных."""
    if not (isinstance(r, dict)
            and all(k in r for k in RESULT_KEYS)
            and isinstance(r["номер"], int)
            and not isinstance(r["номер"], bool)
            and isinstance(r["фио"], str)
            and quiz.NAME_MIN_LEN <= len(r["фио"].strip())
            and len(r["фио"].strip()) <= quiz.NAME_MAX_LEN
            and isinstance(r["дата"], str)
            and bool(r["дата"].strip())
            and isinstance(r["верных"], int)
            and not isinstance(r["верных"], bool)
            and isinstance(r["всего"], int)
            and not isinstance(r["всего"], bool)
            and isinstance(r["процент"], (int, float))
            and not isinstance(r["процент"], bool)
            and isinstance(r["оценка"], str)
            and r["номер"] >= 1
            and r["всего"] >= 1
            and 0 <= r["верных"] <= r["всего"]
            and 0 <= r["процент"] <= PERCENT_MAX
            and r["оценка"] in GRADES):
        return False
    # Процент и оценка сверяются с ПЕРЕСЧИТАННЫМИ значениями:
    # ручная правка файла не завысит ни процент, ни оценку на границе
    expected = round(r["верных"] / r["всего"] * quiz.PERCENT_BASE,
                     quiz.PERCENT_PRECISION)
    if abs(r["процент"] - expected) > PERCENT_TOL:
        return False
    return r["оценка"] == quiz.grade_for(expected)


def load_results():
    """Загружает ведомость; о повреждённых данных сообщает явно."""
    raw = load_json(RESULTS_FILE, None)
    if raw is None:
        return []                      # файла нет — пустая ведомость
    if not isinstance(raw, list):
        print("Предупреждение: файл ведомости повреждён, ведомость пуста.")
        return []
    good, seen, dup = [], set(), 0
    for r in raw:
        if not valid_result(r):
            continue
        if r["номер"] in seen:         # номер уникален в ведомости
            dup += 1
            continue
        seen.add(r["номер"])
        good.append(r)
    skipped = len(raw) - len(good) - dup
    if skipped:
        print("Предупреждение: пропущено повреждённых записей: %d."
              % skipped)
    if dup:
        print("Предупреждение: пропущено записей с повторным номером: %d."
              % dup)
    return good


def save_results(results):
    """Сохраняет ведомость результатов."""
    return save_json(RESULTS_FILE, results)