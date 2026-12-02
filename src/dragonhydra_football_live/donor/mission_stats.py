"""Deterministic football summaries. Every input retains its observation identity."""
from collections import Counter, defaultdict
from math import exp, sqrt
import re
import unicodedata


def team_key(name):
    name = unicodedata.normalize("NFKC", str(name or "")).casefold()
    return re.sub(r"\s+", " ", re.sub(r"^(?:fc |afc )| (?:fc|afc)$", "", name)).strip()


def summarize(matches, team=None):
    """Matches are (date, home, away, home goals, away goals, observation)."""
    n = len(matches)
    if not n:
        return {}
    wins = draws = losses = scored = conceded = both = over = 0
    for _, home, _, hg, ag, _ in matches:
        a, b = (ag, hg) if team and team_key(home) != team_key(team) else (hg, ag)
        wins += a > b
        draws += a == b
        losses += a < b
        scored += a
        conceded += b
        both += min(a, b) > 0
        over += a + b > 2
    return dict(n=n, wins=wins, draws=draws, losses=losses, win_share=wins/n,
                draw_share=draws/n, loss_share=losses/n, goals_for=scored/n,
                goals_against=conceded/n, over_2_5=over/n, under_2_5=1-over/n,
                both_score=both/n, goals_per_match=(scored+conceded)/n)


def poisson(home_rate, away_rate):
    # Adaptive tail truncation with independent marginals and explicit renormalization.
    def masses(rate):
        values = [exp(-rate)]
        total = values[0]
        while total < 1-1e-12 and len(values) < 250:
            values.append(values[-1]*rate/len(values))
            total += values[-1]
        return values
    probs = [0., 0., 0.]
    for i, h in enumerate(masses(home_rate)):
        for j, a in enumerate(masses(away_rate)):
            probs[0 if i>j else 1 if i==j else 2] += h*a
    return dict(zip(("home","draw","away"), (v/sum(probs) for v in probs)))


def ratings(matches):
    """1500 initial, K=20. Same-day matches use start-of-day ratings."""
    from itertools import groupby
    rating = defaultdict(lambda:1500.)
    for _, batch in groupby(sorted(matches,key=lambda r:r[0]), key=lambda r:r[0]):
        changes = Counter()
        for _, h, a, hg, ag, _ in batch:
            h, a = team_key(h),team_key(a)
            diff = (rating[a]-rating[h])/400
            delta = 20*((1 if hg>ag else .5 if hg==ag else 0)-1/(1+10**diff))
            changes[h] += delta
            changes[a] -= delta
        for team, delta in changes.items():
            rating[team] += delta
    return dict(rating)


def wilson(k,n):
    z=1.95996398454
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    width=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0.,center-width),min(1.,center+width)]

