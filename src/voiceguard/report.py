from collections import Counter, defaultdict

STATUSES = ("pass", "warn", "critical", "needs_review")


def write_report(path, store, stats, auditor, judge, alerts):
    status = Counter()
    by_rule = Counter()
    by_ver = defaultdict(Counter)
    for r in store.iter_rows():
        status[r["status"]] += 1
        by_ver[r["agent_version"]][r["status"]] += 1
        for f in r["findings"]:
            by_rule[(f["rule_id"], f["severity"])] += 1
    total = sum(status.values()) or 1

    L = ["# VoiceGuard audit report", ""]
    L += [f"- Records read: {stats.read}, accepted: {stats.accepted}, "
          f"duplicates dropped: {stats.duplicates}, rejected: {stats.rejected}", "",
          "## Verdicts", "", "| Status | Calls | Share |", "|---|---|---|"]
    for s in STATUSES:
        L.append(f"| {s} | {status[s]} | {100 * status[s] / total:.1f}% |")
    L += ["", "## Findings by rule", "", "| Rule | Severity | Findings |", "|---|---|---|"]
    for (rule, sev), n in sorted(by_rule.items()):
        L.append(f"| {rule} | {sev} | {n} |")
    L += ["", "## By agent version", "",
          "| Version | Calls | pass | warn | critical | needs_review | violation rate |",
          "|---|---|---|---|---|---|---|"]
    for v in sorted(by_ver):
        c = by_ver[v]
        n = sum(c.values())
        bad = c["warn"] + c["critical"]
        L.append(f"| {v} | {n} | {c['pass']} | {c['warn']} | {c['critical']} | "
                 f"{c['needs_review']} | {100 * bad / n:.1f}% |")
    band = 100 * auditor.band_calls / max(auditor.total, 1)
    L += ["", "## Soft-check routing", "",
          f"- Calls in the uncertain band (sent to Gemini or review): {auditor.band_calls} ({band:.1f}%)",
          f"- Gemini judge: {'enabled' if judge.enabled else 'disabled (no key), uncertain calls go to review'}",
          f"- Gemini calls made: {judge.calls_made}",
          f"- Critical alerts raised: {alerts.count}", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))