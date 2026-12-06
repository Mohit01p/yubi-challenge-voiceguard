from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from voiceguard.policy import load_policy


def retrieve_rules(text, rule_id, top_k=3):
    rules = load_policy()["rules_text"]
    ids = list(rules)
    try:
        vec = TfidfVectorizer(stop_words="english").fit(list(rules.values()) + [text])
        sims = linear_kernel(vec.transform([text]), vec.transform(list(rules.values()))).ravel()
        ranked = [ids[k] for k in sims.argsort()[::-1] if ids[k] != rule_id]
    except ValueError:
        ranked = [r for r in ids if r != rule_id]
    chosen = [rule_id] + ranked[: top_k - 1]
    return [(r, rules[r]) for r in chosen if r in rules]


def relevant_turns(call, rule_id, k=6):
    turns = call.ordered_turns()
    if len(turns) <= k:
        return list(turns)
    rule_text = load_policy()["rules_text"].get(rule_id, "")
    try:
        vec = TfidfVectorizer(stop_words="english").fit([rule_text] + [t.text for t in turns])
        sims = linear_kernel(vec.transform([rule_text]), vec.transform([t.text for t in turns])).ravel()
    except ValueError:
        return list(turns[:k])
    keep = set()
    for j in sims.argsort()[::-1][: k // 2 + 1]:
        keep.update({j - 1, j, j + 1})
    return [turns[j] for j in sorted(keep) if 0 <= j < len(turns)]