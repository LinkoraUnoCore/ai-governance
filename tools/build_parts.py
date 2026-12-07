#!/usr/bin/env python3
"""Нарезка рабочих частей регламента из полной редакции.

Запуск из корня репозитория:
    python3 tools/build_parts.py            # пересобрать ai-regulation/
    python3 tools/build_parts.py --check    # только сверить, ничего не менять (для CI)

Рабочие части вырезаются дословно. CORE_RULES.md ведётся вручную и в нарезке не участвует,
но входит в MANIFEST.sha256.
"""
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ai-regulation")

PARTS = {
    "MODEL_POLICY": ([3], False),
    "RESOURCE_POLICY": ([4, 5], False),
    "DEVELOPMENT_RULES": ([6, 7, 8, 9, 11, 13, 14, 15, 16], False),
    "TESTING_RULES": ([10], False),
    "SECURITY_RULES": ([12], False),
    "DESIGN_RULES": ([17], False),
    "CONTEXT_RULES": ([18], True),  # плюс подраздел 6.1
    "SPECIFICATION_RULES": ([19], False),
    "GOVERNANCE_RULES": ([20, 21, 22, 23, 24], False),
}


def main():
    check = "--check" in sys.argv[1:]
    reg_path = os.path.join(ROOT, "REGULATION.md")
    if not os.path.exists(reg_path):
        sys.exit("Не найдена полная редакция REGULATION.md")
    reg_name = os.path.basename(reg_path)
    lines = open(reg_path, encoding="utf-8").read().split("\n")

    version_line = next(l for l in lines if l.startswith("Версия "))
    version = re.match(r"Версия (\S+)", version_line).group(1)
    status = version_line.split("|")[-1].strip()
    status = "Редакция " + status[0].lower() + status[1:] + "."

    h2 = [i for i, l in enumerate(lines) if l.startswith("## ")]

    def section(n):
        start = next(i for i in h2 if lines[i].startswith(f"## {n}. "))
        later = [i for i in h2 if i > start]
        body = lines[start:(later[0] if later else len(lines))]
        # блок источников лежит внутри последнего раздела как подзаголовок
        cut = [k for k, l in enumerate(body) if l.startswith("### Официальные источники")]
        if cut:
            body = body[:cut[0]]
        return "\n".join(body).rstrip() + "\n"

    def block(start_prefix, end_prefix):
        s = next(i for i, l in enumerate(lines) if l.startswith(start_prefix))
        e = next(i for i, l in enumerate(lines) if i > s and l.startswith(end_prefix))
        return "\n".join(lines[s:e]).rstrip() + "\n"

    files = {}
    for name, (nums, with_checkpoint) in PARTS.items():
        head = (f"# {name} — рабочая часть регламента v{version}\n"
                f"{status} Источник: {reg_name}, "
                f"разделы {', '.join(str(n) for n in nums)}"
                f"{' и подраздел 6.1' if with_checkpoint else ''}. Текст разделов дословный. "
                f"При расхождении действует полная версия. Ссылки [1–13] — в SOURCES.md.\n\n")
        body = "\n".join(section(n) for n in nums)
        if with_checkpoint:
            body += "\n" + block("### 6.1.", "## 7.")
        files[f"{name}.md"] = head + body

    files["SOURCES.md"] = (f"# SOURCES — источники регламента v{version}\n\n"
                           + block("### Официальные источники", "## Приложение А"))
    files["CORE_RULES.md"] = open(os.path.join(OUT, "CORE_RULES.md"), encoding="utf-8").read()
    manifest = "".join(
        f"{hashlib.sha256(files[n].encode('utf-8')).hexdigest()}  {n}\n" for n in sorted(files))
    files["MANIFEST.sha256"] = manifest

    covered = sorted(n for nums, _ in PARTS.values() for n in nums)
    if covered != list(range(3, 25)):
        sys.exit(f"Разделы 3–24 должны входить в части ровно по одному разу: {covered}")

    diff = []
    for name, content in files.items():
        path = os.path.join(OUT, name)
        current = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if current != content:
            diff.append(name)
            if not check:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)

    ver_path = os.path.join(ROOT, "VERSION")
    file_version = open(ver_path, encoding="utf-8").read().strip() if os.path.exists(ver_path) else None
    if file_version != version:
        if check:
            sys.exit(f"VERSION ({file_version}) не совпадает с версией {reg_name} ({version})")
        with open(ver_path, "w", encoding="utf-8") as f:
            f.write(version + "\n")
        diff.append("../VERSION")

    if check:
        if diff:
            sys.exit("Рабочие части расходятся с полной редакцией: " + ", ".join(sorted(diff)))
        print(f"OK: рабочие части соответствуют {reg_name}")
    else:
        print(f"Собрано из {reg_name}; изменено файлов: {len(diff)}")


if __name__ == "__main__":
    main()
