"""Лексический поиск по базе знаний: подбор релевантных фактов под запрос."""
import re

from core import database

STOPWORDS = {
    "и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то", "все",
    "она", "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за", "бы", "по",
    "только", "ее", "мне", "было", "вот", "от", "меня", "еще", "нет", "о", "из", "ему",
    "теперь", "когда", "даже", "ну", "ли", "если", "уже", "или", "ни", "быть", "был",
    "него", "до", "вас", "уж", "вам", "ведь", "там", "потом", "себя", "ничего", "ей",
    "может", "они", "тут", "где", "есть", "надо", "ней", "для", "мы", "тебя", "их",
    "чем", "была", "сам", "чтоб", "без", "будто", "чего", "раз", "тоже", "себе", "под",
    "будет", "кто", "этот", "того", "потому", "этого", "какой", "совсем", "ним",
    "здесь", "этом", "один", "почти", "мой", "тем", "чтобы", "нее", "были", "куда",
    "зачем", "всех", "никогда", "можно", "при", "наконец", "два", "об", "другой",
    "хоть", "после", "над", "больше", "тот", "через", "эти", "нас", "про", "всего",
    "них", "какая", "много", "три", "эту", "моя", "свою", "этой", "перед", "иногда",
    "лучше", "чуть", "том", "нельзя", "такой", "им", "более", "всегда", "конечно",
    "между", "какие", "каких", "сколько", "какова", "каков",
}


def tokenize(text: str) -> list[str]:
    """Разбивает запрос на значимые слова (без стоп-слов и коротких токенов)."""
    words = re.findall(r"[а-яёa-z0-9]+", text.lower())
    return [w for w in words if len(w) >= 3 and w not in STOPWORDS]


def _score_facts(facts, tokens: list[str], query: str, limit: int):
    query_lower = query.lower().strip()
    scored = []
    for fact in facts:
        title = fact["title"].lower()
        content = fact["content"].lower()
        category = fact["category"].lower()
        score = 0
        for token in tokens:
            if token in title:
                score += 3
            if token in category:
                score += 2
            if token in content:
                score += 1
        if len(query_lower) >= 5 and (query_lower in content or query_lower in title):
            score += 4
        if score > 0:
            scored.append((score, fact))
    scored.sort(key=lambda pair: -pair[0])
    return [fact for _, fact in scored[:limit]]


def keyword_search(object_id: int, query: str, limit: int = 10):
    """Поиск по фактам конкретного объекта."""
    tokens = tokenize(query)
    if not tokens:
        return []
    facts = database.list_facts(object_id)
    return _score_facts(facts, tokens, query, limit)


def keyword_search_all(query: str, limit: int = 10):
    """Поиск по всем объектам базы."""
    tokens = tokenize(query)
    if not tokens:
        return []
    facts = database.list_facts_all()
    return _score_facts(facts, tokens, query, limit)
