#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДЗ 3. Обнаружение аномалий в журналах событий ОС (кейс ГК «Астра») — стартовая заготовка.

Заготовка — это каркас, а не решение: заполните все TODO самостоятельно
в соответствии с КИМ-03 и правилами использования генеративного ИИ
(docs/ai-verification.md).

Журнал — CSV со строками «timestamp;process;event_type;details», где
timestamp — время события в секундах от начала журнала (число с плавающей
точкой), строки упорядочены по времени. Журнал и файл-ответ своего варианта:
    python ../scripts/generate_data.py --variant N --only logs

Запуск: python3 dz03-log-anomalies-starter.py --variant 10 --log logs_events.csv --answers logs_answers.csv
"""
from __future__ import annotations

import argparse
import random
import statistics
import time
import json
from collections import Counter
from datetime import datetime
import matplotlib.pyplot as plt

# Запись журнала: (timestamp, process, event_type, details)
Record = tuple[float, str, str, str]

WINDOW = 10.0  # ширина скользящего окна, секунд (фиксирована КИМ-03)

# ---------------------------------------------------------------------------
# 1. Хеш-таблица с цепочечным хешированием (переносится из ЛР 8)
# ---------------------------------------------------------------------------


class HashTable:
    """Хеш-таблица «ключ → значение» с цепочками (собственная, из ЛР 8).

    Инварианты (проверяются в self_check): каждый ключ лежит в цепочке
    своего бакета; число элементов равно сумме длин цепочек.
    """

    def __init__(self, capacity: int = 8) -> None:
        self.capacity = capacity
        self.size = 0
        self.buckets: list[list[tuple[tuple[str, str], object]]] = [[] for _ in range(capacity)]

    @staticmethod
    def poly_hash(key: tuple[str, str], mod: int) -> int:
        """Полиномиальный хеш строки по модулю mod.

        h(s) = (s[0]·P^(k-1) + s[1]·P^(k-2) + … + s[k-1]) mod mod,
        где s[i] — код символа (ord). Ожидаемое свойство: равномерное
        распределение ключей по бакетам (обосновать в отчёте).
        """
        # TODO: реализовать по схеме Горнера, беря остаток на каждом шаге
        h = 0
        for i in key:
            for char in i:
                h = (h * 31 + ord(char)) % mod
        return h 

    def _index(self, key: tuple[str, str]) -> int:
        """Индекс бакета для ключа (ключи — кортежи строк). Сложность: TODO."""
        # TODO: собственная хеш-функция + приведение к диапазону бакетов
        return self.poly_hash(key, len(self.buckets))


    def put(self, key: tuple[str, str], value: object) -> None:
        """Вставка или обновление; при переполнении — рехеширование.

        Амортизированная сложность: TODO (обосновать в отчёте).
        """
        # TODO: найти ключ в цепочке, обновить или добавить; следить за size
        index = self._index(key)
        bucket = self.buckets[index]
        for i, (k, v) in enumerate(bucket):
            # Проверить совпадение ключей
            if k == key:
                bucket[i] = (k, value)
                return
            # Если совпадают — заменить пару и выйти из метода
        self.size += 1
        bucket.append((key, value))

        if self.size / self.capacity > 0.75:
            self._rehash()

    def get(self, key: tuple[str, str], default: object = None) -> object:
        """Значение по ключу либо default. Ожидаемая сложность: O(1)."""
        # TODO: поиск по цепочке своего бакета
        index = self._index(key)
        bucket = self.buckets[index]
        for i, (k, v) in enumerate(bucket):
            if k == key:
                return v
        return default

    def items(self) -> list[tuple[tuple[str, str], object]]:
        """Все пары (ключ, значение) — для сверки с эталоном (dict/Counter)."""
        # TODO: собрать пары из всех цепочек
        result = []
        for bucket in self.buckets:
            for pair in bucket:
                result.append(pair)
        return result

    def __len__(self) -> int:
        return self.size

    def _rehash(self) -> None:
        """Удвоить число бакетов и заново распределить все пары."""
        # TODO: создать новые бакеты и переложить пары по новым индексам
        new_capacity = len(self.buckets) * 2
        temp_bucket = [[] for _ in range(new_capacity)]
        for bucket in self.buckets:
            for k, v in bucket:
                index = self.poly_hash(k, new_capacity)
                temp_bucket[index].append((k, v))
        self.buckets = temp_bucket
        self.capacity = new_capacity


# ---------------------------------------------------------------------------
# 2. Этапы детектора аномалий
# ---------------------------------------------------------------------------


def parse_log(path: str) -> list[Record]:
    """Чтение журнала CSV «timestamp;process;event_type;details».

    Возвращает список записей (float, str, str, str) в порядке файла.
    Поле details может содержать любые символы, кроме «;» и перевода строки.
    """
    # TODO: построчное чтение, разбор по «;», преобразование timestamp во float
    result = []
    with open(path, 'r', encoding='utf-8') as file:
        next(file, None)
        for line in file:
            line = line.split(";")
            timestamp, process, event_type, details = line
            dt = datetime.fromisoformat("2026-03-01T08:00:03")
            result.append((dt, process, event_type, details))
    return result



def event_frequencies(records: list[Record]) -> HashTable:
    """Частоты типов событий по процессам: ключ (process, event_type) → счётчик.

    Реализуется ТОЛЬКО на собственной HashTable (не dict/Counter).
    Сложность подсчёта по журналу из n записей: O(n).
    """
    # TODO: один проход по журналу; get + put для инкремента счётчика
    ht = HashTable()
    for timestamp, process, event_type, details in records:
        key = (process, event_type)
        value = ht.get(key, 0)
        ht.put(key, value + 1)
    return ht


def burst_windows(records: list[Record], event_type: str,
                  window: float, threshold: int) -> list[tuple[float, float, int]]:
    """Всплесковые аномалии: окна [t; t + window), где событий заданного типа
    больше threshold.

    Контракт (ему же следует наивный эталон _naive_burst_windows): левой
    границей окна поочерёдно берётся каждое событие типа event_type; если
    число таких событий в окне превышает threshold, в результат добавляется
    (t_начала, t_конца, счётчик). Журнал упорядочен по времени.

    Реализовать за ОДИН проход методом двух указателей. Сложность: O(n).
    """
    # TODO: отфильтровать времена событий нужного типа; два указателя по окну
    result = []
    times = []

    for timestamp, process, event, details in records:
        if event == event_type:
            times.append(timestamp)

    left_side = 0
    right_side = 0
    while left_side < len(times):
        while right_side < len(times) and times[right_side] < times[left_side] + window:
            right_side += 1
        if left_side == 0 or times[left_side] != times[left_side - 1]:
            count = right_side - left_side
        if count > threshold:
            result.append((times[left_side], times[left_side] + window, count))
        left_side += 1
    return result


def prefix_function(pattern: str) -> list[int]:
    """Префикс-функция шаблона: pi[i] — длина наибольшего собственного
    префикса подстроки pattern[:i+1], совпадающего с её суффиксом.

    Ожидаемая сложность построения: O(m).
    """
    # TODO: реализовать за линейное время (переходы по pi при несовпадении)
    if len(pattern) <= 0:
        return []
    m = len(pattern)
    i = 1
    j = 0
    result = [0] * m
    while i < m:
        if pattern[i] == pattern[j]:
            result[i] = j+1
            i += 1
            j += 1
        else:
            if j > 0:
                j = result[j-1]
            else:
                result[i] = j
                i += 1
    return result


def find_all(text: str, pattern: str) -> list[int]:
    """Все вхождения pattern в text, включая перекрывающиеся.

    Реализуется алгоритмом из ЛР 7 — КМП или Бойер–Мур; выбор обосновать
    в отчёте (длины сигнатур, размер алфавита, характер текста).
    Ожидаемая сложность: O(n + m).
    """
    # TODO: префикс-функция (КМП) либо таблицы сдвигов (Бойер–Мур)

    if not pattern or len(pattern) > len(text):
        return []
    pi = prefix_function(pattern)
    i = 0
    j = 0
    m = len(pattern)
    n = len(text)
    result = []
    while i < n:
        if text[i] == pattern[j]:
            i += 1
            j += 1
            if j == m:  
                result.append(i - m)
                j = pi[j - 1]
        elif j > 0:
            j = pi[j - 1]
        else:
            i += 1
    return result
    

def find_signatures(records: list[Record],
                    signatures: list[str]) -> list[tuple[int, str, int]]:
    """Сигнатурные аномалии: вхождения сигнатур в поле details.

    Возвращает список (номер строки журнала с нуля, сигнатура, позиция
    вхождения в details), в порядке просмотра журнала. Использует find_all.
    """
    # TODO: пройти по записям, для каждой сигнатуры вызвать find_all
    result = []
    for i, (timestamp, process, event_type, details) in enumerate(records):
        for signature in signatures:
            find_in_record = find_all(details, signature)
            for v in find_in_record:
                    result.append((i, signature, v))
    return result


def load_answer_positions(path: str) -> set[int]:
    """Чтение файла-ответа генератора: номера строк журнала с внедрёнными
    аномалиями (для итоговой верификации детектора, не для разработки!)."""
    # TODO: разобрать файл-ответ, вернуть множество номеров строк
    result = set()
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    for burst in data["bursts"]:
        start = burst["start_index"]
        end = burst["end_index"]
        for i in range(start, end+1):
           result.add(i)
    for signature in data["signatures"]:
       indices = signature["indices"]
       result.update(indices)
    return result



def detector_metrics(found_lines: set[int],
                     answer_lines: set[int]) -> tuple[float, float]:
    """Точность и полнота детектора по файлу-ответу.

    precision = TP / (TP + FP), recall = TP / (TP + FN); при пустом
    множестве found_lines точность считается равной 0.0 (аналогично
    полнота при пустом answer_lines). Возвращает (precision, recall).
    """
    # TODO: пересечения множеств; аккуратно обработать пустые множества
    TP = len(found_lines & answer_lines)
    FP = len(found_lines - answer_lines)
    FN = len(answer_lines - found_lines)
    precision = TP / (TP + FP) if TP + FP > 0 else 0.0
    recall = TP / (TP + FN)  if TP + FN > 0 else 0.0
    return precision, recall


# ---------------------------------------------------------------------------
# 3. Наивные эталоны для сверки (шаг 3 методики верификации)
# ---------------------------------------------------------------------------


def _naive_substring_positions(text: str, pattern: str) -> list[int]:
    """Эталон для поиска сигнатур: все вхождения через str.find (с перекрытиями)."""
    positions: list[int] = []
    start = 0
    while True:
        i = text.find(pattern, start)
        if i == -1:
            return positions
        positions.append(i)
        start = i + 1


def _naive_burst_windows(records: list[Record], event_type: str,
                         window: float, threshold: int) -> list[tuple[float, float, int]]:
    """Наивный эталон окон: двойной цикл O(k²) — только для сверки на малых данных."""
    times = [t for (t, _p, e, _d) in records if e == event_type]
    result: list[tuple[float, float, int]] = []
    for t0 in times:
        cnt = sum(1 for t in times if t0 <= t < t0 + window)
        if cnt > threshold:
            result.append((t0, t0 + window, cnt))
    return result


# ---------------------------------------------------------------------------
# 4. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------


def self_check() -> None:
    """Граничные и типовые случаи + сверка с эталонами из стандартной библиотеки."""
    # --- хеш-таблица: граничные случаи и сверка с dict ---
    ht = HashTable()
    assert ht.get(("sshd", "AUTH_FAIL")) is None      # отсутствующий ключ
    ht.put(("sshd", "AUTH_FAIL"), 1)
    ht.put(("sshd", "AUTH_FAIL"), 2)                  # обновление, а не дубль
    assert ht.get(("sshd", "AUTH_FAIL")) == 2
    assert len(ht.items()) == 1
    rng = random.Random(0)
    reference: dict = {}
    ht2 = HashTable()
    for _ in range(500):                              # сверка с эталоном dict
        key = (f"proc{rng.randint(0, 9)}", f"ev{rng.randint(0, 4)}")
        value = rng.randint(0, 100)
        reference[key] = value
        ht2.put(key, value)
    assert sorted(ht2.items()) == sorted(reference.items())

    # --- частоты: пустой журнал и сверка с collections.Counter ---
    assert event_frequencies([]).items() == []
    demo: list[Record] = [
        (0.0, "init", "START", "boot sequence"),
        (1.5, "sshd", "AUTH_FAIL", "invalid password for root"),
        (2.0, "sshd", "AUTH_FAIL", "invalid password for admin"),
        (3.2, "cron", "EXEC", "job=backup"),
    ]
    ref = Counter((p, e) for (_t, p, e, _d) in demo)
    assert sorted(event_frequencies(demo).items()) == sorted(ref.items())

    # --- скользящее окно: граничные случаи и сверка с наивным эталоном ---
    assert burst_windows([], "AUTH_FAIL", WINDOW, 3) == []
    burst = [(float(i), "sshd", "AUTH_FAIL", "x") for i in range(6)]      # всплеск
    quiet = [(100.0 + 20.0 * i, "sshd", "AUTH_FAIL", "x") for i in range(4)]  # редкие
    events = burst + quiet
    assert burst_windows(events, "AUTH_FAIL", WINDOW, 4) == \
        _naive_burst_windows(events, "AUTH_FAIL", WINDOW, 4)
    assert burst_windows(quiet, "AUTH_FAIL", WINDOW, 1) == []             # не всплеск

    # --- поиск сигнатур: перекрытия, отсутствие вхождений, сверка с str.find ---
    text = "abababa segfault at 0xdead segfault"
    for pattern in ("aba", "segfault", "нет такой строки", "a"):
        assert find_all(text, pattern) == _naive_substring_positions(text, pattern)
    rec: list[Record] = [(0.0, "kernel", "MSG", text)]
    assert [(0, "segfault", 8), (0, "segfault", 27)] == find_signatures(rec, ["segfault"])

    # --- метрики детектора: типовой случай и пустые множества ---
    precision, recall = detector_metrics({1, 2, 3}, {2, 3, 4})
    assert abs(precision - 2 / 3) < 1e-9 and abs(recall - 2 / 3) < 1e-9
    assert detector_metrics(set(), {1}) == (0.0, 0.0)  # детектор ничего не нашёл
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 5. Бенчмарк этапов детектора (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

REPEATS = 5


def bench(fn, *args) -> float:
    """Медиана времени выполнения fn(*args) по REPEATS запускам, с прогревом."""
    fn(*args)  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn(*args)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(
    records: list[Record],
    event_type: str,
    threshold: int,
    signatures: list[str]
) -> None:

    sizes = [
        n for n in (1_000, 3_000, 10_000, 30_000, 100_000)
        if n <= len(records)
    ]

    freq_times = []
    burst_times = []
    signature_times = []

    for n in sizes:
        prefix = records[:n]

        t_freq = bench(event_frequencies, prefix)

        t_burst = bench(
            burst_windows, prefix, event_type, WINDOW, threshold
        )

        t_signature = bench(
            find_signatures, prefix, signatures
        )

        freq_times.append(t_freq)
        burst_times.append(t_burst)
        signature_times.append(t_signature)

        print(f"\nn={n}:")
        print(f"  Частоты:   {t_freq:.6f} с")
        print(f"  Окна:      {t_burst:.6f} с")
        print(f"  Сигнатуры: {t_signature:.6f} с")

    plt.figure(figsize=(10, 6))

    plt.plot(sizes, freq_times, marker="o", label="HashTable")
    plt.plot(sizes, burst_times, marker="o", label="Sliding Window")
    plt.plot(sizes, signature_times, marker="o", label="KMP")

    plt.xlabel("Количество записей")
    plt.ylabel("Время, с")
    plt.title("Производительность этапов детектора")

    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig("benchmark_dz03.png")
    plt.close()


def burst_positions(
    records: list[Record],
    windows: list[tuple[float, float, int]],
    event_type: str
) -> set[int]:

    result = set()
    j = 0

    for i, (timestamp, _, event, _) in enumerate(records):

        while j < len(windows) and timestamp >= windows[j][1]:
            j += 1

        if j == len(windows):
            break

        start, end, _ = windows[j]

        if event == event_type and start <= timestamp < end:
            result.add(i)

    return result


# ---------------------------------------------------------------------------
# 6. Точка входа
# ---------------------------------------------------------------------------


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)

    ap.add_argument("--variant", type=int, required=True)
    ap.add_argument("--log")
    ap.add_argument("--answers")

    ap.add_argument("--event-type")
    ap.add_argument("--threshold", type=int)
    ap.add_argument("--signatures", nargs="+")

    args = ap.parse_args()

    seed = 30 + args.variant
    random.seed(seed)

    self_check()

    if not args.log:
        return

    if (
        args.event_type is None
        or args.threshold is None
        or args.signatures is None
    ):
        ap.error(
            "Укажите --event-type, --threshold и --signatures"
        )

    records = parse_log(args.log)

    print(f"Количество записей: {len(records)}")

    # 1. Частотный анализ

    frequencies = event_frequencies(records)

    print("\nЧастоты событий:")

    for key, count in frequencies.items():
        print(key, count)

    # 2. Поиск всплесковых аномалий

    windows = burst_windows(
        records,
        args.event_type,
        WINDOW,
        args.threshold
    )

    print(f"\nНайдено всплесковых окон: {len(windows)}")

    for start, end, count in windows:
        print(f"[{start}; {end}): {count}")

    # 3. Поиск сигнатурных аномалий

    matches = find_signatures(
        records,
        args.signatures
    )

    print(f"\nНайдено вхождений сигнатур: {len(matches)}")

    for match in matches:
        print(match)

    # 4. Сбор индексов аномальных строк

    found_lines = burst_positions(
        records,
        windows,
        args.event_type
    )

    for line_index, signature, position in matches:
        found_lines.add(line_index)

    print(f"\nАномальных строк: {len(found_lines)}")

    # 5. Бенчмаркинг

    run_benchmarks(
        records,
        args.event_type,
        args.threshold,
        args.signatures
    )

    # 6. Итоговая верификация

    if args.answers:
        answer_lines = load_answer_positions(args.answers)

        precision, recall = detector_metrics(
            found_lines,
            answer_lines
        )

        TP = found_lines & answer_lines
        FP = found_lines - answer_lines
        FN = answer_lines - found_lines

        print("\nВерификация детектора:")

        print(f"TP: {len(TP)}")
        print(f"FP: {len(FP)}")
        print(f"FN: {len(FN)}")

        print(f"Precision: {precision:.4f}")
        print(f"Recall: {recall:.4f}")

        print(f"Ложные срабатывания: {sorted(FP)}")
        print(f"Пропущенные аномалии: {sorted(FN)}")


if __name__ == "__main__":
    main()
