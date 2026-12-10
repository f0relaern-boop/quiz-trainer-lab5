# main.py — QuizTrainer 1.0: тренажёр-тест по дисциплине (вариант 5, CLI)
# Запуск: python main.py; файлы данных лежат рядом с программой
import quiz
import storage


def next_number(results):
    """Следующий номер записи (уникален в пределах ведомости)."""
    return max([r["номер"] for r in results], default=0) + 1


def run_test(bank, results, count):
    """Сценарий теста: ФИО, вопросы, итог, немедленное сохранение."""
    if not bank:
        print("Ошибка: банк вопросов не загружен, тест недоступен.")
        return
    name = quiz.ask_name()
    correct, total = quiz.run_quiz(bank, count)
    percent = quiz.percent_of(correct, total)
    print("\n----- ИТОГ -----")
    print("Верных ответов: %d из %d (%.*f%%)"
          % (correct, total, quiz.PERCENT_PRECISION, percent))
    print("Оценка:", quiz.grade_for(percent))
    number = next_number(results)
    results.append(quiz.make_result(number, name, correct, total))
    if storage.save_results(results):
        print("Результат сохранён (запись №%d)." % number)
    else:
        print("Внимание: результат не записан на диск;"
              " он есть только в памяти сеанса.")


def show_results(results):
    """Ведомость результатов в табличном виде."""
    if not results:
        print("Ведомость пуста.")
        return
    width = quiz.NAME_COLUMN_WIDTH
    date_w = quiz.DATE_COLUMN_WIDTH
    prec = quiz.PERCENT_PRECISION
    print("%3s %-*s %-*s %7s %8s  %s"
          % ("№", width, "ФИО", date_w, "Дата", "Верно", "%", "Оценка"))
    for r in results:
        score = "%d/%d" % (r["верных"], r["всего"])
        name = r["фио"][:width]      # длинные ФИО не ломают таблицу
        date = r["дата"][:date_w]
        print("%3d %-*s %-*s %7s %8.*f  %s"
              % (r["номер"], width, name, date_w, date, score,
                 prec, r["процент"], r["оценка"]))


def delete_result(results):
    """Удаление записи ведомости по номеру с проверкой ввода."""
    if not results:
        print("Ведомость пуста.")
        return
    text = input("Номер записи: ").strip()
    try:
        number = int(text)   # отвергает «два», «²», «1.5» без падения
    except ValueError:
        print("Ошибка: номер должен быть целым числом.")
        return
    for i, r in enumerate(results):
        if r["номер"] == number:
            results.pop(i)
            if storage.save_results(results):
                print("Удалена запись №%d." % number)
            else:
                print("Внимание: удаление не записано на диск;"
                      " при следующем запуске запись вернётся.")
            return
    print("Ошибка: запись №%d не найдена." % number)


def print_menu():
    """Вывод главного меню."""
    print("\n=== ТРЕНАЖЁР-ТЕСТ ПО ДИСЦИПЛИНЕ ===")
    print("1 - пройти тест (все вопросы);  2 - быстрый тест (%d вопросов);"
          % quiz.QUICK_COUNT)
    print("3 - ведомость результатов;      4 - удалить запись;  0 - выход")


def main():
    """Главный цикл: загрузка данных и обработка пунктов меню."""
    bank = storage.load_questions()
    results = storage.load_results()
    print("Загружено вопросов: %d; записей в ведомости: %d."
          % (len(bank), len(results)))
    while True:
        print_menu()
        point = input("Выберите пункт: ").strip()
        if point == "1":
            run_test(bank, results, len(bank))
        elif point == "2":
            run_test(bank, results, quiz.QUICK_COUNT)
        elif point == "3":
            show_results(results)
        elif point == "4":
            delete_result(results)
        elif point == "0":
            if storage.save_results(results):
                print("Данные сохранены. До свидания!")
            else:
                print("Выход: файл ведомости недоступен для записи.")
            break
        else:
            print("Ошибка: нет такого пункта меню.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Данные пишутся после каждой операции, потерь при прерывании нет
        print("\nРабота прервана. Ранее сохранённые данные не потеряны.")