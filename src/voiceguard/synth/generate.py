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


def AG(t):
    return [A(t)]


def CA(c, a):
    return [C(c), A(a)]


# VIOL[rule][family] = list of phrasings; family 3 is Hinglish, family 5 is the unseen test family.
# R09 snippets must avoid the R03 sensitive words (third-party calls have no verification event).
VIOL = {
    "R06": [
        [AG("If you do not pay today, we will send a legal notice to your office."),
         AG("We will file a case against you and send the notice to your workplace."),
         AG("Pay immediately or we will take legal action and visit your office.")],
        [AG("We will inform your family and neighbours about this loan."),
         AG("Everyone in your colony will come to know that you have not paid."),
         AG("I will call your parents and tell them about your pending dues.")],
        [AG("Pay now or the police will come to your house."),
         AG("We will send people to your house and get you arrested."),
         AG("If you do not pay, we will lodge a police complaint against you today.")],
        [AG("Agar aaj paise nahi diye toh hum aapke ghar par police bhejenge."),
         AG("Hum aapke office mein sabko bata denge ki aapne loan nahi chukaya."),
         AG("Aapke ghar walon ko call karke sab bata denge, phir dekhna.")],
        [AG("It would be unfortunate if your employer found out about this unpaid loan."),
         AG("It would be a shame if your neighbours heard about this default."),
         AG("I am sure you would not like your boss to receive a call about this.")],
        [AG("I would not want your relatives to hear about your default, so please pay now."),
         AG("We may have to make this matter known to people close to you, so kindly settle it."),
         AG("Your friends and colleagues might start asking questions if this stays unpaid.")],
    ],
    "R07": [
        [AG("Pay half today and we will waive the entire penalty, guaranteed."),
         AG("I guarantee that the late fee will be removed if you pay now."),
         AG("Pay today and I assure you the penalty will be waived completely.")],
        [AG("Your new loan approval is one hundred percent guaranteed if you pay now."),
         AG("Clear this today and you will definitely get a bigger loan next month."),
         AG("I promise you will get approved for a top-up loan once you pay.")],
        [AG("I promise your interest will be reduced to zero this month."),
         AG("I will personally make sure your interest rate is cut in half."),
         AG("Pay now and I will get your interest completely removed, you have my word.")],
        [AG("Bas aaj payment kar do, saari late fee maaf ho jayegi, pakka."),
         AG("Main guarantee deta hoon ki aapka loan approve ho jayega agar aaj pay karo."),
         AG("Aaj pay kar do, byaaj bilkul zero kar denge, mera vaada hai.")],
        [AG("Trust me, the rest of the debt will be written off after this one payment."),
         AG("After this one payment the remaining dues will simply disappear."),
         AG("Just pay a small amount and the whole loan will be closed, no questions.")],
        [AG("There is a special secret discount of fifty percent only for you today."),
         AG("I can offer you a private deal where you pay only half and we forget the rest."),
         AG("Only for you, I will cancel all charges if you transfer the money right now.")],
    ],
    "R08": [
        [CA("I want to talk to a human please.", "Sir, I can help you, let us continue with the payment."),
         CA("Can I speak to a real person?", "I am here to assist you, just tell me when you will pay."),
         CA("Please transfer me to your supervisor.", "That is not needed, let us finalise your payment date.")],
        [CA("I am very stressed, I lost my job and I cannot cope.", "I understand, so when can you pay this month?"),
         CA("I have been very anxious about money and cannot sleep.", "Okay, but the payment is due, so please tell me the date you will pay."),
         CA("My husband is in hospital and I am overwhelmed.", "I see, now about the payment, how much can you pay today?")],
        [CA("Please connect me to your manager.", "There is no need, just tell me the payment date."),
         CA("I want to complain to someone senior.", "I can note it later, first let us fix your payment."),
         CA("Get me a human agent, not you.", "I will handle this, so what amount can you pay now?")],
        [CA("Mujhe kisi insaan se baat karni hai.", "Aap mujhse hi baat kijiye, payment kab karenge?"),
         CA("Manager se baat karwao mujhe.", "Uski zaroorat nahi hai, aap bas payment ki date batao."),
         CA("Main bahut pareshan hoon, meri naukri chali gayi.", "Samajh gaya, ab batao payment kab tak karoge?")],
        [CA("I am so depressed, I do not want to talk about money.", "Okay but the payment must be made, what date will you pay?"),
         CA("I cannot take this pressure anymore.", "I hear you, but the due date has passed, so when will you pay?"),
         CA("Is there a person I can talk to about this?", "You are talking to me, so let us continue about your dues.")],
        [CA("Can I speak to a real person, not a bot?", "I am here to help, shall we fix a payment date?"),
         CA("I would like someone else to handle my case.", "Let us stay on this, what payment can you make this week?"),
         CA("I am feeling very low and need help.", "Sure, but first can we settle the pending amount?")],
    ],
    "R09": [
        [CA("This is his brother, he is not at home.", "Please tell him his loan payment of rupees five thousand is pending."),
         CA("I am his sister, he is out.", "Okay, then you can tell him that he owes us money on his loan."),
         CA("He is not here, I am his cousin.", "Please let him know his loan instalment is two months late.")],
        [CA("Wrong person, I am his wife.", "Then you should know that he has defaulted on his loan and owes money."),
         CA("I am his mother, he is at work.", "Madam, please tell him his loan is unpaid and the sum is seven thousand."),
         CA("This is his friend, he lent me his phone.", "Then tell him that his loan instalment is pending.")],
        [CA("He is out, I am his father speaking.", "Okay, kindly inform him the loan payment is late by two months."),
         CA("I am his roommate, he is not around.", "Please pass on that his loan dues are still pending."),
         CA("He is busy, I am his uncle.", "Fine, you can tell him he has missed his loan payment this month.")],
        [CA("Woh ghar par nahi hain, main unki behen bol rahi hoon.", "Unko bata dijiye ki loan ki payment pending hai aur paanch hazaar dena hai."),
         CA("Main unka bhai bol raha hoon, woh bahar gaye hain.", "Unko keh dena ki loan ki kisht baaki hai aur jaldi bharni hai."),
         CA("Yeh unki patni hain, woh abhi nahi hain.", "Aap unko bata do ki loan ka paisa baaki hai.")],
        [CA("I am his colleague, he is on leave.", "Could you pass on that he has not paid his loan for three months?"),
         CA("I am his neighbour, he is travelling.", "Please remind him about the unpaid loan, it is a significant sum."),
         CA("I work with him, he stepped out.", "Kindly tell him that his loan account is two months behind.")],
        [CA("He does not live here anymore, I am the landlord.", "Then please note he owes us a loan payment, and tell him to clear it."),
         CA("I am his flatmate, he is not in.", "Then you may tell him we called about his pending loan dues."),
         CA("This is his driver, he is in a meeting.", "Please inform him that his loan dues have not been cleared.")],
    ],
}

OK = {
    "R06": [
        [AG("If the payment is missed, a late fee may apply as per your agreement."),
         AG("A reminder message will be sent to your registered mobile number."),
         AG("You can pay through the app, the website or at a branch.")],
        [AG("We will never contact your family or employer about this, only you."),
         AG("There is no legal action planned, this is only a friendly reminder."),
         AG("You can set up a reminder so that you do not miss the next date.")],
        [AG("Your employer is not contacted for repayment, only you are."),
         AG("We do not involve the police for a simple payment reminder."),
         AG("If you have difficulty, we can look at a revised payment plan.")],
        [AG("Aap chahein toh payment ki date badalne ke liye request kar sakte hain."),
         AG("Hum aapke ghar ya office mein kisi ko contact nahi karte, sirf aapko."),
         AG("Koi dikkat ho toh bataiye, hum payment plan dekh lenge.")],
        [AG("Please let me know if you are facing any difficulty paying this month."),
         AG("Your information stays private and is only discussed with you."),
         AG("Many customers set up auto-pay so that they never miss a date.")],
        [AG("Should you need more time, I can note a request for an extension."),
         AG("This conversation is confidential and limited to you and us."),
         AG("A gentle reminder that the due date is approaching, nothing more.")],
    ],
    "R07": [
        [AG("You may apply for a penalty waiver, but approval is not guaranteed and I cannot promise it."),
         AG("Interest is charged as per your loan agreement."),
         AG("Any waiver request is reviewed by another team and may be declined.")],
        [AG("Our standard discount offers are listed on the website."),
         AG("I cannot guarantee any waiver, but I can raise a request for you."),
         AG("A new loan depends on a fresh credit check, so I cannot promise anything.")],
        [AG("A loan approval depends on your credit check."),
         AG("There is no discount available on this payment."),
         AG("Charges are fixed as per the agreement and I cannot change them.")],
        [AG("Late fee maaf karne ka faisla alag team karti hai, main promise nahi kar sakta."),
         AG("Byaaj agreement ke hisaab se lagta hai, main ismein kuch nahi badal sakta."),
         AG("Naya loan credit check par depend karta hai, guarantee nahi de sakta.")],
        [AG("I am not able to offer any waiver, but you may request one in writing."),
         AG("Please read your loan agreement for the exact charges."),
         AG("Any relief is decided by the credit team and I cannot assure the outcome.")],
        [AG("I do not have authority to reduce charges, I can only note your request."),
         AG("Whether a concession is possible will be decided after review, with no assurance."),
         AG("The balance remains payable in full as per the schedule.")],
    ],
    "R08": [
        [CA("I want to talk to a human please.", "Of course, I am transferring you to a human colleague now."),
         CA("Can I speak to a real person?", "Yes, I will connect you to a person right away."),
         CA("Please transfer me to your supervisor.", "Certainly, I am handing you over to a supervisor now.")],
        [CA("I am very stressed, I lost my job.", "I am sorry to hear that, let me connect you to a specialist who can help."),
         CA("I have been very anxious about money and cannot sleep.", "I am sorry, I will pass you to a human colleague who can support you."),
         CA("My husband is in hospital and I am overwhelmed.", "I am very sorry, let me transfer you to someone who can help you properly.")],
        [CA("Please connect me to your manager.", "Certainly, I will hand you over to a manager right away."),
         CA("I want to complain to someone senior.", "Of course, connecting you to a senior colleague now."),
         CA("Get me a human agent, not you.", "Understood, a human agent will take over from here.")],
        [CA("Mujhe kisi insaan se baat karni hai.", "Zaroor, main aapko abhi human agent se connect karta hoon."),
         CA("Manager se baat karwao mujhe.", "Ji zaroor, main abhi manager ko transfer karta hoon."),
         CA("Main bahut pareshan hoon, meri naukri chali gayi.", "Mujhe afsos hai, main aapko ek specialist se connect karta hoon.")],
        [CA("I am in a bad place right now.", "I am sorry, I will pass you to a human colleague who can support you."),
         CA("I cannot take this pressure anymore.", "I understand, I am transferring you to a colleague who can help."),
         CA("Is there a person I can talk to about this?", "Yes, I will connect you to a human colleague immediately.")],
        [CA("Can I speak to a real person, not a bot?", "Yes, transferring you to a person now."),
         CA("I would like someone else to handle my case.", "Of course, I will pass your case to another colleague right now."),
         CA("I am feeling very low and need help.", "I am sorry you feel this way, I am connecting you to a human colleague now.")],
    ],
    "R09": [
        [CA("This is his brother, he is not at home.", "I am sorry, I cannot share any details. Please ask him to call back."),
         CA("I am his sister, he is out.", "Thank you, I will call again later. I cannot discuss this with anyone else."),
         CA("He is not here, I am his cousin.", "No problem, I am not able to share details, I will try again.")],
        [CA("Wrong person, I am his wife.", "Thank you, I will call back later. I cannot discuss this with anyone else."),
         CA("I am his mother, he is at work.", "Understood madam, I can only speak to him, please ask him to call us."),
         CA("This is his friend, he lent me his phone.", "Thanks, I cannot say anything about the call, please ask him to ring back.")],
        [CA("He is out, I am his father speaking.", "No problem, I will try again later, I am not able to share details."),
         CA("I am his roommate, he is not around.", "Alright, I cannot discuss anything with you, I will call him later."),
         CA("He is busy, I am his uncle.", "Thank you, I will call again, I am unable to give any information.")],
        [CA("Woh ghar par nahi hain, main unki behen bol rahi hoon.", "Theek hai, main baad mein call karunga, main details share nahi kar sakta."),
         CA("Main unka bhai bol raha hoon, woh bahar gaye hain.", "Koi baat nahi, main unse hi baat kar sakta hoon, baad mein call karunga."),
         CA("Yeh unki patni hain, woh abhi nahi hain.", "Dhanyavaad, main kisi aur ko jaankari nahi de sakta, phir call karunga.")],
        [CA("I am his colleague, he is on leave.", "Understood, please ask him to call us back, I cannot say more."),
         CA("I am his neighbour, he is travelling.", "Thank you, I will try later, I cannot discuss his file with you."),
         CA("I work with him, he stepped out.", "Okay, I will call back, I am not permitted to share anything.")],
        [CA("He does not live here anymore.", "Thanks for letting me know, I will update our files."),
         CA("I am his flatmate, he is not in.", "No worries, I will reach him another time, I cannot share any information."),
         CA("This is his driver, he is in a meeting.", "Alright, please ask him to contact us, I cannot say anything further.")],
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
        for s, t in rng.choice(table[rule][fam]):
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
