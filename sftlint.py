#!/usr/bin/env python3
"""sftlint: проверка JSONL-датасетов в формате {"messages": [...]} перед дообучением."""
import argparse
import ast
import json
import re
import sys

__version__ = "0.1.0"
ROLES = {"system", "user", "assistant"}
CODE = re.compile(r"```(?:python|py)[ \t]*\n(.*?)```", re.S)


def check_record(record):
    """Список проблем одной записи."""
    if not isinstance(record, dict):
        return ["запись не является объектом"]
    messages = record.get("messages")
    if not isinstance(messages, list) or not messages:
        return ["нет непустого списка messages"]
    problems, previous = [], None
    for n, m in enumerate(messages, 1):
        if not isinstance(m, dict):
            problems.append(f"реплика {n}: не объект")
            previous = None
            continue
        role, text = m.get("role"), m.get("content")
        if not isinstance(role, str) or role not in ROLES:
            problems.append(f"реплика {n}: неизвестная роль {role!r}")
        elif role == "system" and n != 1:
            problems.append(f"реплика {n}: system не в начале")
        elif role == previous:
            problems.append(f"реплика {n}: две реплики {role} подряд")
        previous = role if isinstance(role, str) else None
        if not isinstance(text, str) or not text.strip():
            problems.append(f"реплика {n}: пустой content")
            continue
        if text.count("```") % 2:
            problems.append(f"реплика {n}: незакрытый блок кода")
        if role == "assistant":
            for code in CODE.findall(text):
                try:
                    ast.parse(code)
                except (SyntaxError, ValueError) as error:
                    problems.append(f"реплика {n}: ошибка в Python-коде: {error.msg if isinstance(error, SyntaxError) else error}")
    last = messages[-1]
    if not isinstance(last, dict) or last.get("role") != "assistant":
        problems.append("диалог не заканчивается ответом assistant")
    return problems


def lint(lines):
    """Возвращает (число записей, [(номер строки, проблема)])."""
    total, issues, seen = 0, [], {}
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        total += 1
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            issues.append((number, f"битый JSON: {error.msg}"))
            continue
        issues += [(number, p) for p in check_record(record)]
        key = json.dumps(record, sort_keys=True, ensure_ascii=False)
        if key in seen:
            issues.append((number, f"дубликат строки {seen[key]}"))
        else:
            seen[key] = number
    return total, issues


def main(argv=None):
    parser = argparse.ArgumentParser(prog="sftlint", description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    failed = False
    for path in args.files:
        try:
            with open(path, encoding="utf-8-sig") as handle:
                total, issues = lint(handle)
        except (OSError, UnicodeDecodeError) as error:
            print(f"{path}: не удалось прочитать: {error}")
            failed = True
            continue
        for number, problem in issues:
            print(f"{path}:{number}: {problem}")
        print(f"{path}: записей {total}, проблем {len(issues)}")
        failed = failed or bool(issues) or total == 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
