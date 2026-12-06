"""Builds the 112-day HSK 5 site: data/*.json + data/vocab/*.tsv + data/course/L??.json
-> index.html (template.html + inline data) and HSK5_plan.md.
Run with a Python that has pypinyin installed."""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).parent
META = json.loads((ROOT / "data" / "meta.json").read_text(encoding="utf-8"))
L = META["lessons"]
NL = len(L)

# ---------- vocabulary ----------
words = {l["n"]: [] for l in L}
seen = set()
for f in sorted((ROOT / "data" / "vocab").glob("*.tsv")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        h, p, ls, ru = line.split("\t")
        flag = ""
        if h.startswith("*"):
            h, flag = h[1:], "*"
        if p[:1].isupper() and not re.search(r"[A-Za-z0-9]", h):
            flag = "N"
        if h in seen:
            continue
        seen.add(h)
        n = int(ls.split(",")[0])
        words[n].append([h, p, ru, flag])
for l in L:
    l["words"] = words[l["n"]]
    assert l["words"], l["n"]

# ---------- schedule: 12 weeks x 3 lessons x 2 days + review, then 4 weeks of exam prep ----------
PART_TASKS = {
    1: ["Повтор карточек «Повтор» (15 мин)",
        "Урок → Слова: прослушай все новые слова, учи их карточками",
        "Урок → Грамматика: все пункты, прочитай примеры вслух",
        "Урок → Тексты: диалог — послушай, потом читай вслух с пиньинем",
        "Урок → Прописи: 10–15 новых иероглифов"],
    2: ["Повтор карточек (15 мин)",
        "Урок → Тексты: текст для чтения без пиньиня, ответь на вопросы",
        "Урок → Говорение: прочитай вслух 5 фраз в микрофон",
        "Урок → Диктант: 5 фраз на слух",
        "Урок → Упражнения: цель 80%+, при ошибках пройди ещё раз",
        "Тест по словам урока (раздел «Тест»)"],
}
days = []
for w in range(NL // 3):
    grp = L[3 * w:3 * w + 3]
    for les in grp:
        for part in (1, 2):
            days.append({"type": "lesson", "lesson": les["n"], "part": part, "tasks": PART_TASKS[part]})
    lo, hi = grp[0]["n"], grp[-1]["n"]
    days.append({"type": "review", "range": [lo, hi],
                 "tasks": ["Карточки «Повтор» — всё, что пора повторить",
                           f"Тест по урокам {lo}–{hi} (40 вопросов)",
                           "Перечитай три текста для чтения без пиньиня и перевода",
                           "Диктант и говорение: по 3 фразы из каждого урока",
                           "Пропиши иероглифы, в которых ошибался"]})


def rv(lo, hi, part):
    if part == "A":
        return {"type": "review", "range": [lo, hi], "tasks": [f"Карточки уроков {lo}–{hi} без пиньиня", f"Тест по урокам {lo}–{hi} (40 вопросов)", "Перечитай тексты для чтения вслух, без пиньиня"]}
    return {"type": "review", "range": [lo, hi], "tasks": [f"Грамматика уроков {lo}–{hi}: перечитай и придумай по своему примеру на каждый пункт", "Переделай упражнения, где меньше 80%", "Диктант: по 2 фразы из каждого урока"]}


def ex(lo, hi, extra=None):
    return {"type": "exam", "range": [lo, hi], "tasks": [f"Пробный экзамен по урокам {lo}–{hi} (раздел «Экзамен»)", "Выпиши ошибки: слова — в карточки, грамматику — в тетрадь"] + (extra or [])}


def rest(t="Отдых. Только карточки «Повтор» 10–15 минут"):
    return {"type": "rest", "range": [1, NL], "tasks": [t]}


errors = {"type": "review", "range": [1, NL], "tasks": ["Работа над ошибками пробного экзамена", "Карточки «Повтор»", "Перечитай грамматику, где были ошибки"]}
days += [rv(1, 9, "A"), rv(1, 9, "B"), rv(10, 18, "A"), rv(10, 18, "B"), ex(1, 18), errors, rest()]
days += [rv(19, 27, "A"), rv(19, 27, "B"), rv(28, 36, "A"), rv(28, 36, "B"), ex(19, 36), errors, rest()]
days += [
    {"type": "review", "range": [1, 18], "tasks": ["Грамматика уроков 1–18: по одному своему примеру на каждый пункт", "Тест 1–18 (40 вопросов)"]},
    {"type": "review", "range": [19, 36], "tasks": ["Грамматика уроков 19–36: по одному своему примеру на каждый пункт", "Тест 19–36 (40 вопросов)"]},
    {"type": "review", "range": [1, 36], "tasks": ["Марафон чтения: тексты для чтения уроков 1–36 без пиньиня", "Ответь на все вопросы к текстам"]},
    {"type": "review", "range": [1, 36], "tasks": ["Марафон аудирования: тест «на слух» 1–36", "Диктант и говорение: по 2 фразы из каждого урока"]},
    ex(1, 36), errors, rest(),
    {"type": "review", "range": [1, 36], "tasks": ["Слабые слова: карточки «Повтор» + тест 1–36 (80 вопросов)", "Письмо: перескажи письменно 2–3 текста своими словами (на HSK 5 есть сочинение)"]},
    ex(1, 36), errors,
    {"type": "review", "range": [1, 36], "tasks": ["Аудирование: прослушай все диалоги без текста", "Тест «на слух» 1–36"]},
    ex(1, 36, ["Итоговая цель — 180+ баллов из 300 (порог HSK 5), лучше 240+"]),
    {"type": "review", "range": [1, 36], "tasks": ["Лёгкий повтор: карточки «Повтор»", "Перечитай любимые тексты"]},
    rest("Отдых перед экзаменом. Удачи на HSK 5!"),
]
for i, d in enumerate(days):
    d["day"], d["week"] = i + 1, i // 7 + 1
assert len(days) == 112, len(days)

# ---------- pinyin ----------
from pypinyin import lazy_pinyin, Style

NAMES = json.loads((ROOT / "data" / "names.json").read_text(encoding="utf-8"))
VOC = {w[0]: w[1] for l in L for w in l["words"]}
VOC.update(NAMES)
RU = {w[0]: w[2] for l in L for w in l["words"]}
NUMS = set("零一二三四五六七八九十百千万第")
TONES = {1: "āēīōūǖ", 2: "áéíóúǘ", 3: "ǎěǐǒǔǚ", 4: "àèìòùǜ"}


def tone(syl):
    for t, ch in TONES.items():
        if any(c in syl for c in ch):
            return t
    return 0


def is_han(tok):
    return any("一" <= c <= "鿿" for c in tok)


def char_py(tok):
    syl = lazy_pinyin(tok, style=Style.TONE, neutral_tone_with_five=False, errors=lambda x: [x])
    if len(syl) != len(tok):
        return "".join(syl)
    out = []
    for i, c in enumerate(tok):
        py = syl[i]
        nxt = syl[i + 1] if i + 1 < len(tok) else None
        if c == "不" and nxt and tone(nxt) == 4:
            py = "bú"
        if c == "一" and is_han(c):
            prev = tok[i - 1] if i else ""
            if prev in NUMS or not nxt or tok[i + 1] in "月号日" or (nxt and not is_han(tok[i + 1])):
                py = "yī"
            else:
                py = "yí" if tone(nxt) in (4, 0) else "yì"
        out.append(py)
    return "".join(out)


def annotate(sent):
    res, fixed = [], set()
    for t in sent.split():
        if "|" in t:  # explicit pinyin: 得|děi
            w, p = t.split("|")
            fixed.add(len(res))
            res.append([w, p])
            continue
        if not is_han(t):
            res.append([t, ""])
            continue
        res.append([t, VOC.get(t) or char_py(t)])
    for i, (t, py) in enumerate(res):
        if i in fixed:
            continue
        nxt = res[i + 1][1] if i + 1 < len(res) else ""
        first = nxt
        if t == "不" and first and tone(first) == 4:
            res[i][1] = "bú"
        if t == "一":
            prev = res[i - 1][0] if i else ""
            nt = res[i + 1][0] if i + 1 < len(res) else ""
            if prev and prev == nt and not (i >= 2 and res[i - 2][0] == "一"):  # 想一想, not 一步一步
                res[i][1] = "yi"
            elif (prev and prev[-1] in NUMS) or not first or nt[:1] in "月号日":
                res[i][1] = "yī"
            else:
                res[i][1] = "yí" if tone(first) in (4, 0) else "yì"
    return res


KNOWN = ROOT / "data" / "known_chars.txt"
SEEN = set(KNOWN.read_text(encoding="utf-8")) if KNOWN.exists() else set()


def new_chars(les):
    out = []
    for w in les["words"]:
        if w[3] == "N":
            continue
        for ch in w[0]:
            if is_han(ch) and ch not in SEEN:
                SEEN.add(ch)
                out.append([ch, w[0], NAMES.get(ch) or char_py(ch), w[2]])
    return out


course = []
for l in L:
    f = ROOT / "data" / "course" / f"L{l['n']:02d}.json"
    if not f.exists():
        print("missing", f.name, file=sys.stderr)
        course.append({"n": l["n"], "grammar": [], "texts": [], "order": [], "fill": [], "chars": new_chars(l)})
        continue
    c = json.loads(f.read_text(encoding="utf-8"))
    assert c["n"] == l["n"], f
    course.append({
        "n": c["n"],
        "grammar": [{"t": g["t"], "d": g["d"], "ex": [[annotate(z), r] for z, r in g["ex"]]} for g in c["grammar"]],
        "texts": [{"t": t["t"], "kind": t["kind"],
                   "lines": [[sp, annotate(z), r] for sp, z, r in t["lines"]],
                   "q": [{"s": annotate(q[0]), "ru": q[1], "o": q[2]} for q in t.get("q", [])]} for t in c["texts"]],
        "order": [{"s": annotate(o[0]), "ru": o[1], "alt": o[2] if len(o) > 2 else ""} for o in c["order"]],
        "fill": [{"s": annotate(x[0]), "ru": x[1], "a": x[2], "o": x[3]} for x in c["fill"]],
        "chars": new_chars(l),
    })
    for x in c["fill"]:
        assert x[2] in x[3] and "＿" in x[0], (l["n"], x)

books = META["books"]
data = {"books": books, "lessons": L, "days": days, "course": course, "ru": RU}
html = (ROOT / "template.html").read_text(encoding="utf-8")
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
(ROOT / "index.html").write_text(html.replace("/*DATA*/null", blob), encoding="utf-8")
json.dump({c["n"]: [x[0] for x in c["chars"]] for c in course}, open(ROOT / "data" / "chars.json", "w", encoding="utf-8"), ensure_ascii=False)

# ---------- Markdown plan ----------
out = ["# Программа HSK 5 — 16 недель, 1,5 часа в день", "",
       "Всё для занятий есть на сайте: https://lars04.github.io/hsk5-trainer/ — грамматика, тексты с озвучкой, прописи, диктант, говорение, упражнения, карточки, тесты и пробный экзамен.",
       "Страницы учебников HSK标准教程 5上/5下 указаны для тех, кто хочет заниматься ещё и по книгам.", "",
       "## Как устроен день (~75 мин)", "",
       "| Блок | Время |", "|---|---|",
       "| Повтор карточек (интервальное повторение) | 15 мин |",
       "| Новые слова или грамматика урока | 25 мин |",
       "| Тексты, говорение, прописи | 20 мин |",
       "| Диктант, упражнения, тест | 15 мин |", "",
       "Каждый урок — 2 дня. Три урока в неделю + день повторения. Недели 13–16 — подготовка к экзамену и пробные экзамены.", ""]
week = 0
for d in days:
    if d["week"] != week:
        week = d["week"]
        out += ["", f"## Неделя {week}", ""]
    if d["type"] == "lesson":
        l = L[d["lesson"] - 1]
        b = books[l["book"]]
        p = l["pages"]
        out.append(f"### День {d['day']} — урок {l['n']} «{l['zh']}» ({l['ru']}), часть {d['part']}")
        if d["part"] == 1:
            out.append(f"- *По желанию* — {b['title']}: стр. {p[0]}–{p[1]} (PDF {p[0] + b['pdfOffset']}–{p[1] + b['pdfOffset']})")
            out.append("- **Грамматика:** " + "; ".join(l["g"]))
            out.append(f"- **Слов в уроке:** {len(l['words'])}")
    else:
        title = {"review": "Повторение", "exam": "Пробный экзамен", "rest": "Отдых"}[d["type"]]
        out.append(f"### День {d['day']} — {title}, уроки {d['range'][0]}–{d['range'][1]}")
    for t in d["tasks"]:
        out.append(f"  - [ ] {t}")
    out.append("")
(ROOT / "HSK5_plan.md").write_text("\n".join(out), encoding="utf-8")
print("days", len(days), "words", sum(len(l["words"]) for l in L), "chars", sum(len(c["chars"]) for c in course))
