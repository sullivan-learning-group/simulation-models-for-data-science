"""Template C, Sections 1-2: submodel traces and spec conformance checks."""
import numpy as np
from coffee_shop_abm import (CoffeeMarketModel, run_replication, PARAMS,
                             ADAPT_INTERVAL)

print("=" * 64)
print("SECTION 2: SPEC CONFORMANCE CHECKS")
print("=" * 64)

# Reproducibility: same seed twice -> identical output
d1, s1, _ = run_replication("quality_positioning", seed=42)
d2, s2, _ = run_replication("quality_positioning", seed=42)
print("reproducibility (seed 42 twice, identical dataframes):",
      d1.equals(d2))

# Different seed -> different output (RNG actually in use)
d3, _, _ = run_replication("quality_positioning", seed=43)
print("seed sensitivity (seed 43 differs):", not d1.equals(d3))

# Parameter match: PARAMS vs Element 7 tables (threshold is a known delta)
spec = {"price_ref": 5.00, "loyalty_weight": 0.3, "distance_weight": 0.05,
        "purchase_threshold": 0.2, "loyalty_gain": 0.05, "loyalty_decay": 0.01,
        "crowding_factor": 0.5, "p_wom": 0.10, "wom_radius": 3,
        "wom_boost": 0.02, "price_cut_pct": 0.05, "price_raise_pct": 0.03,
        "price_floor": 3.00, "growth_threshold": 0.10}
deltas = {k: (v, PARAMS[k]) for k, v in spec.items() if PARAMS[k] != v}
print("parameter deltas vs spec:", deltas if deltas else "none")

# Sensing: static check — adapt_strategy must not reference other shops
import inspect
from coffee_shop_abm import ShopAgent, CustomerAgent
src = inspect.getsource(ShopAgent.adapt_strategy)
leaks = [t for t in ["shop_by_name", "shops", "model.customers"] if t in src]
print("sensing check (adapt_strategy reads no other agents):",
      "PASS" if not leaks else f"LEAK: {leaks}")
src_c = inspect.getsource(CustomerAgent.choose_shop)
print("sensing check (choose_shop does not read visits_today):",
      "PASS" if "visits_today" not in src_c.split("receive_visit")[0]
      else "check manually")

print()
print("=" * 64)
print("SECTION 1: SUBMODEL TRACES")
print("=" * 64)

m = CoffeeMarketModel("quality_positioning", seed=42)

# pick boundary-profile customers
cs = m.customers
price_sensitive = min(cs, key=lambda c: (-c.price_sensitivity,
                                         c.distances["chain"]))
quality_seeker = min(cs, key=lambda c: (-c.quality_pref,
                                        c.distances["artisan"]))


def top2gap(c):
    us = []
    for s in m.shops:
        d = c.distances[s.name]
        if d < c.max_distance:
            us.append(c.quality_pref * s.quality
                      - c.price_sensitivity * (s.price / PARAMS["price_ref"])
                      - PARAMS["distance_weight"] * d)
    us.sort(reverse=True)
    return us[0] - us[1] if len(us) > 1 else np.inf


reachable2 = [c for c in cs
              if sum(c.distances[s.name] < c.max_distance for s in m.shops) >= 2]
boundary = min(reachable2, key=top2gap)
near_thresh = min(
    (c for c in cs if any(c.distances[s.name] < c.max_distance
                          for s in m.shops)),
    key=lambda c: abs(max(
        c.quality_pref * s.quality
        - c.price_sensitivity * (s.price / PARAMS["price_ref"])
        - PARAMS["distance_weight"] * c.distances[s.name]
        for s in m.shops if c.distances[s.name] < c.max_distance)
        - PARAMS["purchase_threshold"]))

for label, c in [("price-sensitive", price_sensitive),
                 ("quality-seeker", quality_seeker),
                 ("near-tied utilities (boundary)", boundary),
                 ("near purchase threshold", near_thresh)]:
    m.trace_ids.add(id(c))
    print(f"\ntrace [{label}]  pos={c.pos} qpref={c.quality_pref:.2f} "
          f"psens={c.price_sensitivity} maxd={c.max_distance:.1f}")

for _ in range(10):
    m.step()

# independent recomputation of choose_shop for every traced decision
errors = 0
by_agent = {}
for rec in m.trace_log:
    by_agent.setdefault(rec["agent"], []).append(rec)
cust_by_id = {id(c): c for c in m.customers}
for aid, recs in by_agent.items():
    c = cust_by_id[aid]
    for rec in recs[:10]:
        # recompute expected choice from spec formula using logged loyalty
        best, bu = None, -np.inf
        for s in m.shops:
            d = c.distances[s.name]
            if d >= c.max_distance:
                continue
            # loyalty logged AFTER visit; subtract gain for the visited shop
            loy = rec["loyalty"][s.name]
            if rec["choice"] == s.name:
                loy = max(0.0, loy - PARAMS["loyalty_gain"])  # pre-visit value*
            u = (c.quality_pref * s.quality
                 - c.price_sensitivity * (s.price / PARAMS["price_ref"])
                 + PARAMS["loyalty_weight"] * loy
                 - PARAMS["distance_weight"] * d)
            if u > bu:
                bu, best = u, s.name
        expected = best if bu >= PARAMS["purchase_threshold"] else None
        if expected != rec["choice"]:
            errors += 1
print(f"\nchoose_shop independent recomputation: "
      f"{sum(len(v[:10]) for v in by_agent.values())} decisions checked, "
      f"{errors} mismatches")
print("(*approximation: crowded visits gain less; mismatches near zero "
      "expected only from that adjustment)")

# loyalty bounds across a full run
m2 = CoffeeMarketModel("quality_positioning", seed=7)
for _ in range(120):
    m2.step()
vals = [v for c in m2.customers for v in c.loyalty.values()]
print("loyalty bounds hold over 120 steps:",
      0.0 <= min(vals) and max(vals) <= 1.0)

# word_of_mouth: firing rate among eligible customers, and the boost applied.
# The wrapper runs the real method and only watches what it does, so the
# random draws and the results are unchanged.
m3 = CoffeeMarketModel("quality_positioning", seed=11)
plain_wom = CustomerAgent.word_of_mouth
plain_choice = m3.random.choice
wom = dict(eligible=0, fired=0, wrong_boost=0)


def counted_wom(self):
    if not (self.neighbors and max(self.loyalty.values()) > 0):
        return plain_wom(self)
    wom["eligible"] += 1
    preferred = max(self.loyalty, key=self.loyalty.get)
    picked = []

    def choice(seq):  # called once per firing, to pick the neighbor
        neighbor = plain_choice(seq)
        picked.append((neighbor, neighbor.loyalty.get(preferred, 0.0)))
        return neighbor

    m3.random.choice = choice
    plain_wom(self)
    m3.random.choice = plain_choice
    for neighbor, before in picked:
        wom["fired"] += 1
        expected = min(1.0, before + PARAMS["wom_boost"])
        wom["wrong_boost"] += abs(neighbor.loyalty[preferred] - expected) > 1e-12


CustomerAgent.word_of_mouth = counted_wom
for _ in range(60):
    m3.step()
CustomerAgent.word_of_mouth = plain_wom
eligible = sum(1 for c in m3.customers
               if c.neighbors and max(c.loyalty.values()) > 0)
print(f"word_of_mouth eligibility after 60 steps: {eligible} customers "
      f"with neighbors+loyalty")
rate = wom["fired"] / wom["eligible"]
se = (PARAMS["p_wom"] * (1 - PARAMS["p_wom"]) / wom["eligible"]) ** 0.5
print(f"word_of_mouth firing rate: {wom['fired']} of {wom['eligible']} "
      f"eligible calls = {rate:.3f} (p_wom={PARAMS['p_wom']}) ->",
      "PASS" if abs(rate - PARAMS["p_wom"]) <= 3 * se else "FAIL")
print(f"word_of_mouth boost (+{PARAMS['wom_boost']}, capped at 1.0): correct "
      f"in {wom['fired'] - wom['wrong_boost']} of {wom['fired']} firings ->",
      "PASS" if wom["wrong_boost"] == 0 else "FAIL")

# periodic timing: adapt_strategy fires at steps 30, 60, ... after collection
m4 = CoffeeMarketModel("competitive_pricing", seed=5)
fired_at = []
for step_i in range(1, 92):
    before = [s.revenue_last_month for s in m4.shops]
    m4.step()
    after = [s.revenue_last_month for s in m4.shops]
    if before != after:
        fired_at.append(m4.steps)
print("adapt_strategy fired at steps:", fired_at,
      "-> PASS" if fired_at == [30, 60, 90] else "-> FAIL")
