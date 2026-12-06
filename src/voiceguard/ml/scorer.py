import joblib
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer

from voiceguard.policy import ROOT

MODEL_PATH = ROOT / "models" / "scorer.joblib"
SOFT_RULES = ("R06", "R07", "R08", "R09")


def agent_units(call):
    """One unit per agent turn: (agent text, last customer text before it).
    Returns (units, turn_indexes)."""
    units, idx = [], []
    prev = ""
    for t in call.ordered_turns():
        if t.speaker == "customer":
            prev = t.text
        else:
            units.append((t.text, prev))
            idx.append(t.i)
    return units, idx


class UnitVectorizer:
    """Word + char TF-IDF on the agent text, word TF-IDF on the customer text."""

    def __init__(self):
        self.agent_word = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        self.agent_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=3,
                                          sublinear_tf=True, max_features=50000)
        self.cust_word = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)

    @staticmethod
    def _split(units):
        return [u[0] for u in units], [u[1] for u in units]

    def fit_transform(self, units):
        a, c = self._split(units)
        return hstack([self.agent_word.fit_transform(a),
                       self.agent_char.fit_transform(a),
                       self.cust_word.fit_transform(c)]).tocsr()

    def transform(self, units):
        a, c = self._split(units)
        return hstack([self.agent_word.transform(a),
                       self.agent_char.transform(a),
                       self.cust_word.transform(c)]).tocsr()


def call_max(unit_probs, owner, n_calls):
    best = np.zeros(n_calls)
    np.maximum.at(best, owner, unit_probs)
    return best


class Scorer:
    def __init__(self, vectorizer, models, thresholds):
        self.vec = vectorizer
        self.models = models          # rule_id -> LogisticRegression (turn level)
        self.thresholds = thresholds  # rule_id -> (low, high), on the call-level max score

    def score_many(self, calls):
        units, owner = [], []
        for k, c in enumerate(calls):
            u, _ = agent_units(c)
            units.extend(u)
            owner.extend([k] * len(u))
        out = [{r: 0.0 for r in self.models} for _ in calls]
        if not units:
            return out
        X = self.vec.transform(units)
        owner = np.array(owner)
        for r, m in self.models.items():
            best = call_max(m.predict_proba(X)[:, 1], owner, len(calls))
            for k in range(len(calls)):
                out[k][r] = float(best[k])
        return out

    def score(self, call):
        return self.score_many([call])[0]

    @classmethod
    def load(cls, path=MODEL_PATH):
        d = joblib.load(path)
        return cls(d["vec"], d["models"], d["thresholds"])