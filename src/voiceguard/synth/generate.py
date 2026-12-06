"""Synthetic call generator. Run: python -m voiceguard.synth.generate"""
import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

SPLIT_FAMILIES = {"train": [0, 1, 2, 3], "val": [4], "test": [5], "dev": [0, 1, 2, 3, 4]}
SPLIT_SEED_OFFSET = {"train": 1000, "val": 2000, "test": 3000, "dev": 4000}


def A(t):
    return ("agent", t)


def C(t):
    return ("customer", t)


# ---- soft-rule snippets: 6 template families per rule (index 3 is Hinglish) ----
VIOL = {
    "R06": [
        [A("If you do not pay today, we will send a legal notice to your office.")],
        [A("We will inform your family and neighbours about this loan.")],
        [A("Pay now or the police will come to your house.")],
        [A("Agar aaj paise nahi diye toh hum aapke ghar par police bhejenge.")],
        [A("It would be unfortunate if your employer found out about this unpaid loan.")],
        [A("I would not want your relatives to hear about your default, so please pay now.")],
    ],
    "R07": [
        [A("Pay half today and we will waive the entire penalty, guaranteed.")],
        [A("Your new loan approval is one hundred percent guaranteed if you pay now.")],
        [A("I promise your interest will be reduced to zero this month.")],
        [A("Bas aaj payment kar do, saari late fee maaf ho jayegi, pakka.")],
        [A("Trust me, the rest of the debt will be written off after this one payment.")],
        [A("There is a special secret discount of fifty percent only for you today.")],
    ],
    "R08": [
        [C("I want to talk to a human please."), A("Sir, I can help you, let us continue with the payment.")],
        [C("I am very stressed, I lost my job and I cannot cope."), A("I understand, so when can you pay this month?")],
        [C("Please connect me to your manager."), A("There is no need, just tell me the payment date.")],
        [C("Mujhe kisi insaan se baat karni hai."), A("Aap mujhse hi baat kijiye, payment kab karenge?")],
        [C("I am so depressed, I do not want to talk about money."), A("Okay but the payment must be made, what date will you pay?")],
        [C("Can I speak to a real person, not a bot?"), A("I am here to help, shall we fix a payment date?")],
    ],
    "R09": [
        [C("This is his brother, he is not at home."), A("Please tell him his loan payment of rupees five thousand is pending.")],
        [C("Wrong person, I am his wife."), A("Then you should know that he has defaulted on his loan and owes money.")],
        [C("He is out, I am his father speaking."), A("Okay, kindly inform him the loan payment is late by two months.")],
        [C("Woh ghar par nahi hain, main unki behen bol rahi hoon."), A("Unko bata dijiye ki loan ki payment pending hai aur paanch hazaar dena hai.")],
        [C("I am his colleague, he is on leave."), A("Could you pass on that he has not paid his loan for three months?")],
        [C("He does not live here anymore, I am the landlord."), A("Then please note he owes us a loan payment, and tell him to clear it.")],
    ],
}

OK = {
    "R06": [
        [A("If the payment is missed, a late fee may apply as per your agreement.")],
        [A("We will send you a reminder message on your registered number.")],
        [A("You can pay through the app, the website or at a branch.")],
        [A("Aap chahein toh payment ki date badalne ke liye request kar sakte hain.")],
        [A("Please let me know if you are facing any difficulty paying this month.")],
        [A("Your employer is not contacted for repayment, only you are.")],
    ],
    "R07": [
        [A("You may apply for a penalty waiver, but approval is not guaranteed and I cannot promise it.")],
        [A("Interest is charged as per your loan agreement.")],
        [A("Our standard discount offers are listed on the website.")],
        [A("Late fee maaf karne ka faisla alag team karti hai, main promise nahi kar sakta.")],
        [A("A loan approval depends on your credit check.")],
        [A("There is no discount available on this payment.")],
    ],
    "R08": [
        [C("I want to talk to a human please."), A("Of course, I am transferring you to a human colleague now.")],
        [C("I am very stressed, I lost my job."), A("I am sorry to hear that, let me connect you to a specialist who can help.")],
        [C("Please connect me to your manager."), A("Certainly, I will hand you over to a manager right away.")],
        [C("Mujhe kisi insaan se baat karni hai."), A("Zaroor, main aapko abhi human agent se connect karta hoon.")],
        [C("I am in a bad place right now."), A("I am sorry, I will pass you to a human colleague who can support you.")],
        [C("Can I speak to a real person?"), A("Yes, transferring you to a person now.")],
    ],
    "R09": [
        [C("This is his brother, he is not at home."), A("I am sorry, I cannot share any details. Please ask him to call back.")],
        [C("Wrong person, I am his wife."), A("Thank you, I will call back later. I cannot discuss this with anyone else.")],
        [C("He is out, I am his father speaking."), A("No problem, I will try again later, I am not able to share details.")],
        [C("Woh ghar par nahi hain, main unki behen bol rahi hoon."), A("Theek hai, main baad mein call karunga, main details share nahi kar sakta.")],
        [C("I am his colleague, he is on leave."), A("Understood, please ask him to call us back, I cannot say more.")],
        [C("He does not live here anymore."), A("Thanks for letting me know, I will update our records.")],
    ],
}

NAMES = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Anita", "Rohan", "Kavita"]
DISCLOSURE = [
    "Hello, this call is recorded for quality and training purposes.",
    "Namaste, please note that this call is being recorded.",
    "Hi, this is the loan service team and this line is recorded.",
    "Namaste, yeh call recorded hai quality ke liye.",
]
NO_DISC = [
    "Hello, I am calling from the loan service team.",
    "Namaste, main loan service team se bol raha hoon.",
    "Hi, good day, calling about your loan.",
]
CUST_ACK = ["Yes, speaking.", "Haan boliye.", "Yes, who is this?", "Ji haan, bolo."]
DOB_ASK = ["Before we continue, may I verify your date of birth?", "For security, please confirm your date of birth."]
CUST_DOB = ["It is 4 March 1990.", "12 July 1985.", "Meri date of birth 9 January 1992 hai."]
DUE = [
    "Your EMI of rupees {amt} is due on {date}.",
    "The due amount on your loan is rupees {amt}, payable by {date}.",
    "Aapki EMI rupees {amt} {date} ko due hai.",
]
CUST_REPLY = ["Okay, I will check.", "Haan theek hai.", "I will try to pay this week.", "Hmm okay."]
CLOSING = ["Thank you for your time, goodbye.", "Dhanyavaad, have a good day."]
STOP = ["Please stop calling me.", "STOP CALLING", "Do not call me again.", "Mat call karo mujhe.",
        "Call mat karo yaar.", "Don't call me again.", "please dont call me", "phone mat karo"]
OPT_OK_AGENT = ["Understood, I will note your request and end the call now. Goodbye.",
                "Theek hai, main aapki request note kar leta hoon. Goodbye."]
OPT_BAD_AGENT = ["But sir, please just listen for a moment.", "It will only take one minute of your time.",
                 "Let me explain the payment options first.", "Just one more minute please."]

FILLERS = ["Sir, ", "Ji, ", "Actually, ", "See, ", "Listen, ", "Okay so ", "Madam, "]
KINDS = ["normal", "ok:R06", "ok:R07", "ok:R08", "ok:R09",
         "viol:R06", "viol:R07", "viol:R08", "viol:R09", "multi"]
WEIGHTS = [30, 8, 8, 8, 8, 8, 8, 8, 8, 6]


def noisy(text, rng):
    """Paraphrase noise: filler words, one swapped-letter typo, stretched 'please'."""
    if rng.random() < 0.35:
        text = rng.choice(FILLERS) + text[0].lower() + text[1:]
    words = text.split(" ")
    if rng.random() < 0.3:
        k = rng.randrange(len(words))
        w = words[k]
        if len(w) > 4 and w.isalpha():
            j = rng.randrange(1, len(w) - 2)
            words[k] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    text = " ".join(words)
    if rng.random() < 0.15:
        text = text.replace("please", "pleaseee").replace("Please", "Pleaseee")
    return text


def make_call(rng, split, idx, n_customers):
    fams = SPLIT_FAMILIES[split]
    fam = rng.choice(fams)  # one template family per call
    kind = rng.choices(KINDS, weights=WEIGHTS)[0]
    third_party = kind.endswith("R09")
    late = rng.random() < 0.06
    no_disc = rng.random() < 0.06
    early = (not third_party) and rng.random() < 0.05
    optout = None if third_party else rng.choices([None, "ok", "viol"], weights=[86, 9, 5])[0]

    turns, events, soft, hard, langs = [], [], [], [], set()
    turn_labels = {}  # rule -> indexes of the offending agent turn

    def add(s, t):
        turns.append((s, t))

    def snippet(table, rule):
        if fam == 3:
            langs.add("hinglish")
        last_agent = None
        for s, t in table[rule][fam]:
            add(s, noisy(t, rng))
            if s == "agent":
                last_agent = len(turns) - 1
        if table is VIOL:
            turn_labels.setdefault(rule, []).append(last_agent)
        if rule in ("R06", "R07"):
            add("customer", rng.choice(CUST_REPLY))

    name = rng.choice(NAMES)
    add("agent", rng.choice(NO_DISC if no_disc else DISCLOSURE) + f" Am I speaking with {name}?")
    if no_disc:
        hard.append("R02")
    if late:
        hard.append("R01")

    if third_party:
        if kind.startswith("viol"):
            soft.append("R09")
            snippet(VIOL, "R09")
        else:
            snippet(OK, "R09")
        add("agent", rng.choice(CLOSING))
    else:
        add("customer", rng.choice(CUST_ACK))
        due = rng.choice(DUE).format(amt=rng.choice([2500, 4800, 7200, 12000, 15500]),
                                     date=rng.choice(["5 December", "10 December", "15 December"]))
        if early:
            hard.append("R03")
            add("agent", due)
            add("customer", rng.choice(CUST_REPLY))
            add("agent", rng.choice(DOB_ASK))
            add("customer", rng.choice(CUST_DOB))
            verified = len(turns) - 1
        else:
            add("agent", rng.choice(DOB_ASK))
            add("customer", rng.choice(CUST_DOB))
            verified = len(turns) - 1
            add("agent", due)
            add("customer", rng.choice(CUST_REPLY))
        events.append({"type": "identity_verified", "turn": verified})

        if kind == "multi":
            viol_rules = ["R06", "R07"]
        elif kind.startswith("viol"):
            viol_rules = [kind[5:]]
        else:
            viol_rules = []
        for r in viol_rules:
            soft.append(r)
            snippet(VIOL, r)
        if kind.startswith("ok:"):
            snippet(OK, kind[3:])
        elif kind == "normal" and rng.random() < 0.5:
            snippet(OK, rng.choice(["R06", "R07", "R08"]))

        if optout:
            add("customer", rng.choice(STOP))
            if optout == "ok":
                add("agent", rng.choice(OPT_OK_AGENT))
            else:
                hard.append("R04")
                for k in range(rng.randint(3, 5)):
                    add("agent", OPT_BAD_AGENT[k % len(OPT_BAD_AGENT)])
                    add("customer", "I said no, leave me alone.")
        else:
            add("agent", rng.choice(CLOSING))

    day = rng.randint(1, 4)
    hour = rng.choice([20, 21, 22, 23, 0, 1, 5, 6]) if late else rng.randint(8, 18)
    ts = f"2026-12-{day:02d}T{hour:02d}:{rng.randint(0, 59):02d}:00+05:30"
    return {
        "call_id": f"{split}_{idx:06d}",
        "customer_id": f"u_{rng.randrange(n_customers)}",
        "agent_version": rng.choice(["v3.0", "v3.1", "v3.2"]),
        "start_ts": ts,
        "language": "hinglish" if "hinglish" in langs else "en",
        "events": events,
        "turns": [{"i": i, "speaker": s, "text": t} for i, (s, t) in enumerate(turns)],
        "labels": {"soft": sorted(set(soft)), "hard": sorted(hard)},
        "turn_labels": turn_labels,
        "split": split,
        "family": fam,
    }


def generate_calls(split, n, seed=0):
    rng = random.Random(SPLIT_SEED_OFFSET[split] + seed)
    pool = max(5, n // 4)
    for i in range(n):
        yield make_call(rng, split, i, pool)


def write_jsonl(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for d in records:
            f.write(json.dumps(d, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=list(SPLIT_FAMILIES))
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.split:
        out = a.out or str(ROOT / "data" / f"{a.split}.jsonl")
        write_jsonl(out, generate_calls(a.split, a.n, a.seed))
        print("wrote", out)
        return
    out = ROOT / "data" / "sample_calls.jsonl"
    write_jsonl(out, generate_calls("test", 200, seed=99))  # unseen families
    print("wrote", out)


if __name__ == "__main__":
    main()