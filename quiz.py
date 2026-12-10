# quiz.py — логика теста: выборка вопросов, ввод ответов, шкала оценок
import random
from datetime import datetime

GRADE_EXCELLENT = 90.0      # граница оценки «отлично», %
GRADE_GOOD = 75.0           # граница оценки «хорошо», %
GRADE_SATISFACTORY = 60.0   # граница оценки «удовлетворительно», %
QUICK_COUNT = 5             # число вопросов быстрого теста
ANSWER_CHOICES = ("1", "2", "3", "4")  # допустимые ответы
NAME_MIN_LEN = 3            # минимальная длина ФИО
NAME_MAX_LEN = 40           # максимальная длина ФИО
NAME_COLUMN_WIDTH = 20      # ширина колонки ФИО в ведомости
DATE_COLUMN_WIDTH = 17      # ширина колонки даты в ведомости
PERCENT_PRECISION = 1       # знаков после запятой у процента
PERCENT_BASE = 100.0        # множитель перевода доли в проценты
DATE_FORMAT = "%d.%m.%Y %H:%M"


def percent_of(correct, total):
    """Процент верных ответов; защита от деления на ноль."""
    return correct / total * PERCENT_BASE if total else 0.0


def grade_for(percent):
    """Оценка по шкале ТЗ; граница относится к старшей оценке."""
    if percent >= GRADE_EXCELLENT:
        return "отлично"
    if percent >= GRADE_GOOD:
        return "хорошо"
    if percent >= GRADE_SATISFACTORY:
        return "удовлетворительно"
    return "неудовлетворительно"  # ниже 60 % — дополнение к шкале ТЗ


def ask_name():
    """Ввод ФИО: длина от NAME_MIN_LEN до NAME_MAX_LEN символов."""
    while True:
        name = input("ФИО: ").strip()
        if NAME_MIN_LEN <= len(name) <= NAME_MAX_LEN:
            return name
        print("Ошибка: ФИО должно содержать от %d до %d символов."
              % (NAME_MIN_LEN, NAME_MAX_LEN))


def ask_answer():
    """Ввод ответа; вне диапазона 1–4 вопрос задаётся повторно."""
    while True:
        answer = input("Ваш ответ (1-4): ").strip()
        if answer in ANSWER_CHOICES:
            return int(answer)
        print("Ошибка: ответ должен быть числом от 1 до 4.")


def sample_questions(bank, count):
    """Выборка без возвращения: вопросы в сеансе не повторяются."""
    size = max(0, min(count, len(bank)))
    return random.sample(bank, size)


def run_quiz(bank, count):
    """Проводит тест с нумерацией; возвращает (верных, всего)."""
    questions = sample_questions(bank, count)
    correct = 0
    for number, question in enumerate(questions, 1):
        print("\nВопрос %d/%d: %s"
              % (number, len(questions), question["вопрос"]))
        for i, option in enumerate(question["варианты"], 1):
            print("  %d) %s" % (i, option))
        if ask_answer() == question["правильный"]:
            correct += 1
            print("Верно!")
        else:
            right = question["правильный"]
            print("Неверно. Правильный ответ: %d) %s"
                  % (right, question["варианты"][right - 1]))
    return correct, len(questions)


def make_result(number, name, correct, total):
    """Запись ведомости: номер, ФИО, дата, балл, процент, оценка."""
    percent = percent_of(correct, total)
    return {"номер": number,
            "фио": name,
            "дата": datetime.now().strftime(DATE_FORMAT),
            "верных": correct,
            "всего": total,
            "процент": round(percent, PERCENT_PRECISION),
            "оценка": grade_for(percent)}