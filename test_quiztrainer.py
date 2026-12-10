# test_quiztrainer.py — тестирование QuizTrainer 1.0
# 34 кейса: 30 из таблицы 4.1 ПЗ + 4 на усиленную валидацию ведомости
import contextlib
import csv
import io
import json
import os
import tempfile
from unittest import mock

import quiz
import storage
import main as app

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CASES = []


# ---------- служебные средства ----------
def case(name, data, expected):
    def deco(fn):
        CASES.append((name, data, expected, fn))
        return fn
    return deco


def eq(got, want):
    if got != want:
        raise AssertionError("ожидалось %r, получено %r" % (want, got))


def contains(text, part):
    if part not in text:
        raise AssertionError("в выводе нет %r" % part)


@contextlib.contextmanager
def sandbox():
    old_q, old_r = storage.QUESTIONS_FILE, storage.RESULTS_FILE
    with tempfile.TemporaryDirectory() as d:
        storage.QUESTIONS_FILE = os.path.join(d, "questions.json")
        storage.RESULTS_FILE = os.path.join(d, "results.json")
        try:
            yield d
        finally:
            storage.QUESTIONS_FILE, storage.RESULTS_FILE = old_q, old_r


def run_cap(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(*a)
    return r, buf.getvalue()


def run_io(inputs, fn, *a):
    buf = io.StringIO()
    with mock.patch("builtins.input", side_effect=list(inputs)):
        with contextlib.redirect_stdout(buf):
            r = fn(*a)
    return r, buf.getvalue()


def write_json(path, data, enc="utf-8"):
    with open(path, "w", encoding=enc) as f:
        json.dump(data, f, ensure_ascii=False)


def make_bank(n=20):
    return [{"вопрос": "Вопрос %d?" % i,
             "варианты": ["в%d-1" % i, "в%d-2" % i, "в%d-3" % i, "в%d-4" % i],
             "правильный": (i % 4) + 1} for i in range(1, n + 1)]


def make_rec(num=1, correct=18, total=20, name="Иванов И.И."):
    p = quiz.percent_of(correct, total)
    return {"номер": num, "фио": name, "дата": "09.12.2026 12:00",
            "верных": correct, "всего": total,
            "процент": round(p, 1), "оценка": quiz.grade_for(p)}


def answers(bank, wrong_from=None):
    out = []
    for i, q in enumerate(bank):
        right = q["правильный"]
        out.append(str(right % 4 + 1) if wrong_from is not None
                   and i >= wrong_from else str(right))
    return out


BANK = make_bank(20)
ERR_ANSWER = "Ошибка: ответ должен быть числом от 1 до 4"
ERR_NAME = "от 3 до 40 символов"
ERR_INT = "Ошибка: номер должен быть целым числом"


# ================= КЕЙСЫ 1–30 (из таблицы 4.1) =================
@case("Нормальный: быстрый тест",
      "пункт 2; ФИО «Аноним Аноним АНоним»; 2 верных из 5",
      "40.0 %, «неудовлетворительно», запись №1 с ФИО и датой")
def c01():
    with sandbox():
        rs = []
        b5 = BANK[:5]
        with mock.patch("quiz.sample_questions", return_value=b5):
            run_io(["Аноним Аноним АНоним"] + answers(b5, 2),
                   app.run_test, BANK, rs, 5)
        eq((rs[0]["номер"], rs[0]["процент"], rs[0]["оценка"]),
           (1, 40.0, "неудовлетворительно"))
        eq(len(storage.load_results()), 1)


@case("Нормальный: полный тест, все верно",
      "пункт 1; 20 верных ответов", "100.0 %, «отлично»")
def c02():
    with sandbox():
        rs = []
        with mock.patch("quiz.sample_questions", return_value=BANK):
            run_io(["Иванов И.И."] + answers(BANK), app.run_test, BANK, rs, 20)
        eq((rs[0]["процент"], rs[0]["оценка"]), (100.0, "отлично"))


def _grade(k, percent, grade):
    with mock.patch("quiz.sample_questions", return_value=BANK):
        c, t = run_io(answers(BANK, k), quiz.run_quiz, BANK, 20)[0]
    r = quiz.make_result(1, "Иванов И.И.", c, t)
    eq((r["процент"], r["оценка"]), (percent, grade))


@case("Граница «отлично»", "18 верных из 20", "90.0 %, «отлично»")
def c03():
    _grade(18, 90.0, "отлично")


@case("Граница «хорошо»", "15 верных из 20", "75.0 %, «хорошо»")
def c04():
    _grade(15, 75.0, "хорошо")


@case("Граница «удовлетворительно»", "12 верных из 20",
      "60.0 %, «удовлетворительно»")
def c05():
    _grade(12, 60.0, "удовлетворительно")


@case("Ниже порога", "11 верных из 20", "55.0 %, «неудовлетворительно»")
def c06():
    _grade(11, 55.0, "неудовлетворительно")


@case("Ответ вне диапазона", "«5», затем «0»",
      "Ошибка: ответ должен быть числом от 1 до 4; вопрос повторён")
def c07():
    r, out = run_io(["5", "0", "1"], quiz.ask_answer)
    eq(r, 1)
    eq(out.count(ERR_ANSWER), 2)


@case("Пустая строка в ответе", "пустая строка",
      "то же сообщение, повторный ввод")
def c08():
    r, out = run_io(["", "1"], quiz.ask_answer)
    eq(r, 1)
    contains(out, ERR_ANSWER)


@case("Буквы вместо ответа", "«два»", "то же сообщение, без падения")
def c09():
    r, out = run_io(["два", "1"], quiz.ask_answer)
    eq(r, 1)
    contains(out, ERR_ANSWER)


@case("ФИО пустое и 1 символ", "пустая строка; «А»",
      "Ошибка: ФИО должно содержать от 3 до 40 символов")
def c10():
    r, out = run_io(["", "А", "Иванов И.И."], quiz.ask_name)
    eq(r, "Иванов И.И.")
    eq(out.count(ERR_NAME), 2)


@case("Очень длинная строка", "ФИО 41 символ",
      "то же сообщение, повторный ввод")
def c11():
    r, out = run_io(["А" * 41, "Иванов И.И."], quiz.ask_name)
    eq(r, "Иванов И.И.")
    contains(out, ERR_NAME)


@case("Границы длины ФИО", "«И И» (3 символа); 40 символов",
      "принято; в ведомости ФИО обрезано до 20")
def c12():
    r1, _ = run_io(["И И"], quiz.ask_name)
    long_name = "А" * 40
    r2, _ = run_io([long_name], quiz.ask_name)
    eq(r1, "И И")
    eq(len(r2), 40)
    _, out = run_cap(app.show_results, [make_rec(name=long_name)])
    contains(out, "А" * 20)
    if "А" * 21 in out:
        raise AssertionError("ФИО не обрезано до 20 символов")


@case("Буквы вместо номера записи", "пункт 4, «два»",
      "Ошибка: номер должен быть целым числом")
def c13():
    with sandbox():
        rs = [make_rec(1)]
        _, out = run_io(["два"], app.delete_result, rs)
        contains(out, ERR_INT)
        eq(len(rs), 1)


@case("Надстрочная цифра как номер", "пункт 4, «²»",
      "то же сообщение, без падения")
def c14():
    with sandbox():
        rs = [make_rec(1)]
        _, out = run_io(["\u00b2"], app.delete_result, rs)
        contains(out, ERR_INT)
        eq(len(rs), 1)


@case("Несуществующий номер", "пункт 4, «99» и «0»",
      "Ошибка: запись №99 не найдена; запись №0 не найдена")
def c15():
    with sandbox():
        rs = [make_rec(1)]
        _, o1 = run_io(["99"], app.delete_result, rs)
        _, o2 = run_io(["0"], app.delete_result, rs)
        contains(o1, "запись №99 не найдена")
        contains(o2, "запись №0 не найдена")


@case("Повторное удаление",
      "ведомость с №1 и №2: удалить №1, затем снова №1",
      "Удалена запись №1; затем запись №1 не найдена")
def c16():
    with sandbox():
        rs = [make_rec(1), make_rec(2)]
        _, o1 = run_io(["1"], app.delete_result, rs)
        _, o2 = run_io(["1"], app.delete_result, rs)
        contains(o1, "Удалена запись №1.")
        contains(o2, "запись №1 не найдена")
        eq([r["номер"] for r in rs], [2])


@case("Пустая ведомость", "пункты 3 и 4 при отсутствии results.json",
      "Ведомость пуста.")
def c17():
    with sandbox():
        _, o1 = run_cap(app.show_results, [])
        _, o2 = run_io([], app.delete_result, [])
        contains(o1, "Ведомость пуста.")
        contains(o2, "Ведомость пуста.")


@case("Несуществующий пункт меню", "«7», затем пустая строка",
      "Ошибка: нет такого пункта меню")
def c18():
    with sandbox():
        write_json(storage.QUESTIONS_FILE, BANK)
        _, out = run_io(["7", "", "0"], app.main)
        eq(out.count("нет такого пункта меню"), 2)


@case("Битые записи ведомости", "results.json содержит [1, 2]",
      "Предупреждение: пропущено повреждённых записей: 2; Ведомость пуста.")
def c19():
    with sandbox():
        write_json(storage.RESULTS_FILE, [1, 2])
        r, out = run_cap(storage.load_results)
        eq(r, [])
        contains(out, "пропущено повреждённых записей: 2")


@case("Ведомость не список", "results.json содержит {}",
      "Предупреждение: файл ведомости повреждён, ведомость пуста.")
def c20():
    with sandbox():
        write_json(storage.RESULTS_FILE, {})
        r, out = run_cap(storage.load_results)
        eq(r, [])
        contains(out, "файл ведомости повреждён")


@case("Недопустимые значения записи", "верных 25 при всего 20",
      "запись отброшена с предупреждением")
def c21():
    with sandbox():
        bad = make_rec(1)
        bad["верных"] = 25
        write_json(storage.RESULTS_FILE, [bad])
        r, out = run_cap(storage.load_results)
        eq(r, [])
        contains(out, "пропущено повреждённых записей: 1")


@case("Вопрос с 3 вариантами", "правка банка",
      "вопрос №N повреждён и пропущен; загружено 19")
def c22():
    with sandbox():
        bank = make_bank(20)
        bank[4]["варианты"] = ["a", "b", "c"]
        write_json(storage.QUESTIONS_FILE, bank)
        r, out = run_cap(storage.load_questions)
        eq(len(r), 19)
        contains(out, "вопрос №5 повреждён и пропущен")


@case("Дубликат вопроса", "копия вопроса в конец банка",
      "вопрос №N дублируется и пропущен; загружено 20")
def c23():
    with sandbox():
        write_json(storage.QUESTIONS_FILE, BANK + [BANK[0]])
        r, out = run_cap(storage.load_questions)
        eq(len(r), 20)
        contains(out, "дублируется и пропущен")


@case("Банк отсутствует", "переименован questions.json",
      "файл не найден, тест недоступен; ведомость работает")
def c24():
    with sandbox():
        bank, out = run_cap(storage.load_questions)
        eq(bank, [])
        contains(out, "тест недоступен")
        rs = []
        _, o2 = run_io([], app.run_test, bank, rs, 5)
        contains(o2, "банк вопросов не загружен")
        eq(len(rs), 0)
        _, o3 = run_cap(app.show_results, [make_rec(1)])
        contains(o3, "Иванов И.И.")


@case("Файл банка с меткой BOM", "questions.json в UTF-8 с BOM",
      "Загружено вопросов: 20")
def c25():
    with sandbox():
        write_json(storage.QUESTIONS_FILE, BANK, enc="utf-8-sig")
        eq(len(storage.load_questions()), 20)


@case("Запуск из другого каталога", "cd /d D:\\ затем python main.py",
      "банк найден, ведомость рядом с программой")
def c26():
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        try:
            os.chdir(d)
            if not os.path.isabs(storage.QUESTIONS_FILE):
                raise AssertionError("путь к банку не абсолютный")
            if storage.load_json(storage.QUESTIONS_FILE, None) is None:
                raise AssertionError("банк не найден из другого каталога")
            prog = os.path.dirname(os.path.abspath(storage.__file__))
            eq(os.path.dirname(storage.RESULTS_FILE), prog)
        finally:
            os.chdir(old)


@case("Отказ записи", "results.json недоступен для записи",
      "Внимание: результат не записан на диск; временный файл не остаётся")
def c27():
    with sandbox():
        rs = []
        b5 = BANK[:5]
        with mock.patch("quiz.sample_questions", return_value=b5):
            with mock.patch("storage.os.replace",
                            side_effect=OSError("Отказано в доступе")):
                _, out = run_io(["Иванов И.И."] + answers(b5),
                                app.run_test, BANK, rs, 5)
                contains(out, "Внимание: результат не записан на диск")
                eq(len(rs), 1)
                _, o2 = run_io(["1"], app.delete_result, rs)
                contains(o2, "Внимание: удаление не записано на диск")
        if os.path.exists(storage.RESULTS_FILE + ".tmp"):
            raise AssertionError("остался временный файл .tmp")


@case("Перезапуск", "выход, повторный запуск",
      "ведомость восстановлена полностью")
def c28():
    with sandbox():
        storage.save_results([make_rec(1, 2, 5, "Аноним Аноним АНоним"),
                              make_rec(2)])
        loaded = storage.load_results()
        eq([r["номер"] for r in loaded], [1, 2])
        eq(loaded[0]["процент"], 40.0)
        eq(loaded[0]["фио"], "Аноним Аноним АНоним")


@case("Прерывание работы", "Ctrl+C в меню",
      "Работа прервана. Ранее сохранённые данные не потеряны.")
def c29():
    with sandbox():
        write_json(storage.QUESTIONS_FILE, BANK)
        try:
            with mock.patch("builtins.input", side_effect=KeyboardInterrupt):
                with contextlib.redirect_stdout(io.StringIO()):
                    app.main()
        except KeyboardInterrupt:
            pass
        else:
            raise AssertionError("KeyboardInterrupt не проброшен")
        with open(os.path.join(BASE_DIR, "main.py"), encoding="utf-8") as f:
            src = f.read()
        contains(src, "except (KeyboardInterrupt, EOFError)")
        contains(src, "Ранее сохранённые данные не потеряны")


@case("Статическая проверка кода", "просмотр листинга модулей Python",
      "длина строк не более 79, отступы 4 пробела, именованные константы")
def c30():
    for name in ("main.py", "quiz.py", "storage.py"):
        with open(os.path.join(BASE_DIR, name), encoding="utf-8") as f:
            lines = f.read().splitlines()
        for i, line in enumerate(lines, 1):
            if len(line) > 79:
                raise AssertionError("%s:%d длина %d > 79"
                                     % (name, i, len(line)))
            if "\t" in line:
                raise AssertionError("%s:%d табуляция" % (name, i))
            if line != line.rstrip():
                raise AssertionError("%s:%d хвостовые пробелы" % (name, i))
    for const in ("GRADE_EXCELLENT", "QUICK_COUNT", "NAME_MAX_LEN",
                  "PERCENT_PRECISION", "DATE_COLUMN_WIDTH"):
        if not hasattr(quiz, const):
            raise AssertionError("нет константы " + const)


# ================= КЕЙСЫ 31–34 (новая усиленная валидация) =================
@case("Несогласованный процент",
      "верных 1 из 20, в файле 100.0 %",
      "запись отброшена с предупреждением")
def c31():
    with sandbox():
        bad = make_rec(1, 1, 20)
        bad["процент"], bad["оценка"] = 100.0, "отлично"
        write_json(storage.RESULTS_FILE, [bad])
        r, out = run_cap(storage.load_results)
        eq(r, [])
        contains(out, "пропущено повреждённых записей: 1")


@case("Несогласованная оценка",
      "18 из 20, 90.0 %, оценка «хорошо»",
      "запись отброшена с предупреждением")
def c32():
    with sandbox():
        bad = make_rec(1, 18, 20)
        bad["оценка"] = "хорошо"
        write_json(storage.RESULTS_FILE, [bad])
        r, out = run_cap(storage.load_results)
        eq(r, [])
        contains(out, "пропущено повреждённых записей: 1")


@case("Подмена на границе шкалы",
      "899 из 1000 (89.9 %), в файле 90.0 % и «отлично»",
      "запись отброшена: оценка не завышается через допуск")
def c33():
    with sandbox():
        bad = make_rec(1, 899, 1000)
        bad["процент"], bad["оценка"] = 90.0, "отлично"
        write_json(storage.RESULTS_FILE, [bad])
        r, out = run_cap(storage.load_results)
        eq(r, [])
        contains(out, "пропущено повреждённых записей: 1")


@case("Повторные номера в ведомости",
      "две записи с номером 1",
      "остаётся первая, вторая отброшена с предупреждением")
def c34():
    with sandbox():
        write_json(storage.RESULTS_FILE,
                   [make_rec(1, 18, 20), make_rec(1, 10, 20)])
        r, out = run_cap(storage.load_results)
        eq([x["номер"] for x in r], [1])
        eq(r[0]["верных"], 18)
        contains(out, "повторным номером: 1")


# ---------- прогон и отчёт ----------
def main_run():
    rows = []
    passed = 0
    print("Тестирование QuizTrainer 1.0 — 34 кейса\n")
    for i, (name, data, expected, fn) in enumerate(CASES, 1):
        try:
            fn()
            fact, verdict = "совпадает", "пройден"
            passed += 1
        except Exception as err:
            fact = "%s: %s" % (type(err).__name__, err)
            verdict = "ПРОВАЛЕН"
        rows.append((i, name, data, expected, fact, verdict))
        print("%2d. %-38s %s" % (i, name[:38], verdict))

    failed = [r for r in rows if r[5] != "пройден"]
    print("\nИТОГ: %d из %d пройдено, провалов: %d"
          % (passed, len(rows), len(failed)))
    if failed:
        print("\nПроваленные кейсы:")
        for r in failed:
            print("  №%d %s — %s" % (r[0], r[1], r[4]))

    head = ("№", "Сценарий", "Входные данные",
            "Ожидаемый результат", "Факт", "Вывод")
    txt = os.path.join(BASE_DIR, "test_report.txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write("Таблица тест-кейсов QuizTrainer 1.0\n")
        f.write("Всего: %d; пройдено: %d; провалов: %d\n\n"
                % (len(rows), passed, len(failed)))
        for r in rows:
            f.write("Кейс %d. %s\n" % (r[0], r[1]))
            f.write("  Входные данные: %s\n" % r[2])
            f.write("  Ожидаемый результат: %s\n" % r[3])
            f.write("  Факт: %s\n" % r[4])
            f.write("  Вывод: %s\n\n" % r[5])

    csv_path = os.path.join(BASE_DIR, "test_report.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(head)
        w.writerows(rows)

    print("\nОтчёты сохранены:\n  %s\n  %s" % (txt, csv_path))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main_run())