#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДЗ 2. Эксперимент: высота BST и деградация операций — стартовая заготовка.

Заготовка — это каркас, а не решение: заполните все TODO самостоятельно
в соответствии с КИМ-02 (Cases) и правилами использования генеративного ИИ
(docs/ai-verification.md). Класс BST из ЛР 5 рекомендуется подключить как
модуль; ниже дан минимальный узел и сигнатуры на случай автономного запуска.

Запуск: python3 dz02-bst-height-starter.py --variant N
"""
from __future__ import annotations

import argparse
import random
import statistics
import time
import math
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# 1. Узел и итеративная вставка
#    Внимание: на упорядоченном потоке дерево вырождается в список глубиной
#    до 10^4, поэтому вставка и обходы должны быть итеративными —
#    рекурсивные варианты вызовут RecursionError.
# ---------------------------------------------------------------------------


class Node:
    """Узел BST: ключ и ссылки на левое и правое поддеревья."""

    __slots__ = ("key", "left", "right")

    def __init__(self, key: int) -> None:
        self.key = key
        self.left: Node | None = None
        self.right: Node | None = None


def insert_iter(root: Node | None, key: int) -> Node:
    """Итеративная вставка ключа в BST; возвращает корень дерева.

    Дубликаты игнорируются (ключи в эксперименте уникальны).
    """
    # TODO: спуститься от корня циклом до свободной позиции и подвесить узел
    if root is None:
        root = Node(key)
        return root
    i = root
    while True:
        if i.key > key:
            if i.left is not None:
                i = i.left
            else:
                i.left = Node(key)
                break
        elif i.key < key:
            if i.right is not None:
                i = i.right
            else:
                i.right = Node(key)
                break
        else:
            break
    return root


def build_bst(keys: list[int]) -> Node | None:
    """Строит BST последовательной итеративной вставкой ключей."""
    root: Node | None = None
    for key in keys:
        root = insert_iter(root, key)
    return root


# ---------------------------------------------------------------------------
# 2. Измеряемые величины: высота и средняя глубина узла
# ---------------------------------------------------------------------------


def tree_height(root: Node | None) -> int:
    """Высота дерева: число рёбер на самом длинном пути от корня до листа.

    Пустое дерево: -1; один узел: 0. Реализовать итеративно
    (обход в ширину или в глубину с явным стеком/очередью).
    """
    # TODO: реализовать итеративный обход с отслеживанием глубины
    if root == None:
        return -1
    stack = [(root, 0)]
    max_depth = 0
    while stack:
        node, depth = stack.pop()
        max_depth = max(max_depth, depth)

        if node.left is not None:
            stack.append((node.left, depth + 1))

        if node.right is not None:
            stack.append((node.right, depth + 1))
    return max_depth


def sum_depths(root: Node | None) -> int:
    """Сумма глубин всех узлов (глубина корня — 0). Итеративно."""
    # TODO: обойти дерево, накапливая глубину каждого узла
    if root == None:
        return 0
    stack = [(root, 0)]
    sum_depth = 0
    while stack:
        node, depth = stack.pop()
        sum_depth += depth

        if node.left is not None:
            stack.append((node.left, depth + 1))

        if node.right is not None:
            stack.append((node.right, depth + 1))
    return sum_depth


def count_nodes(root: Node | None) -> int:
    """Число узлов дерева. Итеративно."""
    # TODO: реализовать подсчёт узлов
    if root == None:
        return 0
    stack = [root]
    count_nodes = 0
    while stack:
        node = stack.pop()
        count_nodes += 1

        if node.left is not None:
            stack.append(node.left,)

        if node.right is not None:
            stack.append(node.right)
    return count_nodes


def avg_depth(root: Node | None) -> float:
    """Средняя глубина узла: sum_depths / count_nodes (0.0 для пустого)."""
    # TODO: выразить через sum_depths и count_nodes, обработать пустое дерево
    if root == None:
        return 0.0
    return sum_depths(root) / count_nodes(root)


def inorder_keys(root: Node | None) -> list[int]:
    """Ключи in-order-обхода (итеративно, с явным стеком) — для верификации."""
    # TODO: реализовать итеративный in-order
    if root == None:
        return []
    current = root
    stack = []
    result = []
    while current is not None or stack:
        if current is not None:
            stack.append(current)
            current = current.left

        else: 
            current = stack.pop()
            result.append(current.key)
            current = current.right

    return result




# ---------------------------------------------------------------------------
# 3. Верификация (шаги 1–3 методики docs/ai-verification.md)
# ---------------------------------------------------------------------------


def self_check() -> None:
    """Граничные деревья, аналитические значения, сверка с эталоном sorted()."""
    # Граничные случаи: пустое дерево и один узел
    assert tree_height(None) == -1
    assert avg_depth(None) == 0.0
    single = build_bst([42])
    assert tree_height(single) == 0
    assert count_nodes(single) == 1

    # Типовой случай: [2, 1, 3] — идеально сбалансированное дерево из 3 узлов
    small = build_bst([2, 1, 3])
    assert tree_height(small) == 1
    assert sum_depths(small) == 2  # 0 (корень) + 1 + 1

    # Вырожденный случай: упорядоченные ключи 1..n дают "список"
    n = 100
    degenerate = build_bst(list(range(1, n + 1)))
    assert tree_height(degenerate) == n - 1
    assert avg_depth(degenerate) == (n - 1) / 2  # (0+1+...+(n-1)) / n

    # Сверка с эталоном стандартной библиотеки: инвариант BST —
    # in-order-обход совпадает с sorted() на случайных наборах ключей
    rng = random.Random(0)
    for _ in range(200):
        keys = rng.sample(range(-1000, 1000), rng.randint(1, 60))
        root = build_bst(keys)
        assert inorder_keys(root) == sorted(keys)
        assert count_nodes(root) == len(keys)
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 4. Эксперимент и каркас замеров (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [100, 300, 1_000, 3_000, 10_000]  # геометрический шаг, n до 10^4
REPEATS = 5


def random_keys(n: int, rng: random.Random) -> list[int]:
    """n уникальных случайных ключей (детерминированно по seed варианта)."""
    return rng.sample(range(10 * n), n)


def ordered_keys(n: int) -> list[int]:
    """n упорядоченных ключей 1..n — худший поток вставок для BST."""
    return list(range(1, n + 1))


def bench_search(root: Node | None, queries: list[int]) -> float:
    """Медиана времени поиска всех ключей queries по REPEATS запускам."""

    def run() -> None:
        for q in queries:
            node = root
            while node is not None and node.key != q:
                node = node.left if q < node.key else node.right

    run()  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        run()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)



def run_experiment(seed: int) -> None:
    """Сравнение высоты, средней глубины и времени поиска в BST."""
    rng = random.Random(seed)

    heights_rand = []
    heights_ord = []
    depths_rand = []
    depths_ord = []
    search_rand = []
    search_ord = []

    print(
        f"{'n':>7} {'h_случ':>8} {'d_случ':>8} "
        f"{'h_упор':>8} {'d_упор':>8} {'log2(n)':>8} "
        f"{'t_случ,с':>12} {'t_упор,с':>12}"
    )

    for n in SIZES:
        # Одинаковые ключи, но разный порядок вставки
        keys_ord = ordered_keys(n)
        keys_rand = keys_ord.copy()
        rng.shuffle(keys_rand)

        root_rand = build_bst(keys_rand)
        root_ord = build_bst(keys_ord)

        # Высота деревьев
        h_rand = tree_height(root_rand)
        h_ord = tree_height(root_ord)

        # Средняя глубина
        d_rand = avg_depth(root_rand)
        d_ord = avg_depth(root_ord)

        # Одинаковые поисковые запросы для двух деревьев
        queries = rng.sample(keys_ord, min(n, 100))

        t_rand = bench_search(root_rand, queries)
        t_ord = bench_search(root_ord, queries)

        heights_rand.append(h_rand)
        heights_ord.append(h_ord)
        depths_rand.append(d_rand)
        depths_ord.append(d_ord)
        search_rand.append(t_rand)
        search_ord.append(t_ord)

        print(
            f"{n:>7} {h_rand:>8} {d_rand:>8.1f} "
            f"{h_ord:>8} {d_ord:>8.1f} "
            f"{math.log2(n):>8.1f} "
            f"{t_rand:>12.6f} {t_ord:>12.6f}"
        )

    # Опорные кривые
    log_values = [math.log2(n) for n in SIZES]

    # График 1: высота BST
    plt.figure(figsize=(10, 6))

    plt.plot(SIZES, heights_rand, "o-", label="Случайный BST")
    plt.plot(SIZES, heights_ord, "o-", label="Упорядоченный BST")
    plt.plot(SIZES, log_values, "--", label="log2(n)")
    plt.plot(SIZES, SIZES, "--", label="n")

    plt.xlabel("Количество узлов n")
    plt.ylabel("Высота дерева h")
    plt.title("Зависимость высоты BST от количества узлов")
    plt.legend()
    plt.grid(True)

    plt.savefig("bst_height.png", dpi=150, bbox_inches="tight")
    plt.close()

    # График 2: средняя глубина
    plt.figure(figsize=(10, 6))

    plt.plot(SIZES, depths_rand, "o-", label="Случайный BST")
    plt.plot(SIZES, depths_ord, "o-", label="Упорядоченный BST")
    plt.plot(SIZES, log_values, "--", label="log2(n)")
    plt.plot(SIZES, SIZES, "--", label="n")

    plt.xlabel("Количество узлов n")
    plt.ylabel("Средняя глубина узла")
    plt.title("Зависимость средней глубины узла от n")
    plt.legend()
    plt.grid(True)

    plt.savefig("bst_avg_depth.png", dpi=150, bbox_inches="tight")
    plt.close()

    print("\nГрафики сохранены:")
    print("bst_height.png")
    print("bst_avg_depth.png")



def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check()
    run_experiment(seed)


if __name__ == "__main__":
    main()
