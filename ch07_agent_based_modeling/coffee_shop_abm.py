"""Neighborhood coffee market — agent-based model (Chapter 7).

Generated from the ODD specification in Template_A_ABM_coffee_shop.md
following the Template B architecture. Mesa >= 3, < 4.

ODD -> code mapping:
  Element 2 (entities)            -> CustomerAgent, ShopAgent
  Element 3 (process/scheduling)  -> CoffeeMarketModel.step()
  Element 4 (sensing/observation) -> access discipline in agent methods;
                                     DataCollector configuration
  Element 5 (initialization)      -> CoffeeMarketModel.__init__
  Element 7 (submodels)           -> named methods: decay_loyalty,
                                     choose_shop, update_loyalty,
                                     word_of_mouth, adapt_strategy
  Section 8 (experiments)         -> run_scenario()

Build assumptions added beyond the spec (flagged for the author):
  - Shop coordinates: chain (23, 27), artisan (31, 31), owner (21, 19);
    transit center at (25, 25).
  - Customer placement: 75% Gaussian around transit center (sigma = 6,
    clipped to grid), 25% uniform. (Calibrated from 60%/sigma 8: with
    the spec's max_distance mean of 8 cells, wider placement left most
    customers unable to reach any shop.)
  - CALIBRATION DELTA vs spec Element 7: purchase_threshold -0.30
    (proposed value 0.2 produced a ~99% daily skip rate — see the
    validation report).
  - max_distance ~ Lognormal(mean 8 cells) implemented with sigma = 0.5.
  - word_of_mouth is skipped while the speaker's max loyalty is 0
    (no preferred shop exists yet).
  - "Reachable" uses Euclidean distance; word-of-mouth radius uses
    grid-cell (Chebyshev) distance <= 3.
  - Price-war detection rule (per Template B): at least two shops cut
    price, their first cuts fall within 60 days of each other, and at
    least one price falls 10% or more below base_price.
"""

import numpy as np
import pandas as pd
from mesa import Agent, Model
from mesa.datacollection import DataCollector

# --------------------------------------------------------------------------
# Element 7 parameter tables (values verbatim from the spec)
# --------------------------------------------------------------------------
PARAMS = {
    "price_ref": 5.00,
    "loyalty_weight": 0.3,
    "distance_weight": 0.05,
    "purchase_threshold": -0.30,  # calibrated; proposed 0.2 gave ~99% skip
    "loyalty_gain": 0.05,
    "loyalty_decay": 0.01,
    "crowding_factor": 0.5,
    "p_wom": 0.10,
    "wom_radius": 3,
    "wom_boost": 0.02,
    "price_cut_pct": 0.05,
    "price_raise_pct": 0.03,
    "price_floor": 3.00,
    "growth_threshold": 0.10,
}

GRID_W, GRID_H = 50, 50
TRANSIT_CENTER = (25, 25)
STEPS_PER_RUN = 365
ADAPT_INTERVAL = 30

BASE_SHOPS = {
    "chain": dict(pos=(23, 27), quality=0.55, base_price=4.00, capacity=250,
                  strategy="cut_price", drop_threshold=0.10, food_margin=0.0),
    "artisan": dict(pos=(31, 31), quality=0.90, base_price=6.50, capacity=80,
                    strategy="reduce_hours", drop_threshold=0.15, food_margin=0.0),
}
OWNER_POS = (21, 19)

SCENARIOS = {
    "baseline": {},
    "quality_positioning": dict(pos=OWNER_POS, quality=0.75, base_price=4.40,
                                capacity=150, strategy="hold",
                                drop_threshold=0.10, food_margin=0.0),
    "competitive_pricing": dict(pos=OWNER_POS, quality=0.75, base_price=4.00,
                                capacity=150, strategy="cut_price",
                                drop_threshold=0.10, food_margin=0.0),
    "differentiation": dict(pos=OWNER_POS, quality=0.75, base_price=4.40,
                            capacity=110, strategy="hold",
                            drop_threshold=0.10, food_margin=2.50),
}


class CustomerAgent(Agent):
    """Element 2: customer entity. Sensing (Element 4): may read shop
    price, quality, and location; may NOT read visits_today before
    choosing (crowding is experienced, not observed)."""

    def __init__(self, model, pos, income_level, quality_pref,
                 price_sensitivity, max_distance):
        super().__init__(model)
        self.pos = pos
        self.income_level = income_level
        self.quality_pref = quality_pref
        self.price_sensitivity = price_sensitivity
        self.max_distance = max_distance
        self.loyalty = {}          # keyed by shop name
        self.visit_counts = {}     # for repeat-visit reporting only
        self.chosen_shop_today = None
        self.distances = {}        # precomputed at model init
        self.neighbors = []        # customers within wom_radius (precomputed)

    # ---- Submodel: decay_loyalty (step process 2) ----
    def decay_loyalty(self):
        d = self.model.p["loyalty_decay"]
        for name in self.loyalty:
            self.loyalty[name] = max(0.0, self.loyalty[name] - d)

    # ---- Submodel: choose_shop (step process 3) ----
    def choose_shop(self):
        p = self.model.p
        best_names, best_u = [], -np.inf
        for shop in self.model.shops:
            if not shop.active:
                continue
            dist = self.distances[shop.name]
            if dist >= self.max_distance:
                continue
            u = (self.quality_pref * shop.quality
                 - self.price_sensitivity * (shop.price / p["price_ref"])
                 + p["loyalty_weight"] * self.loyalty.get(shop.name, 0.0)
                 - p["distance_weight"] * dist)
            noise_sd = p.get("choice_noise_sd", 0.0)
            if noise_sd:
                u += self.model.np_rng.normal(0.0, noise_sd)
            if u > best_u + 1e-12:
                best_u, best_names = u, [shop.name]
            elif abs(u - best_u) <= 1e-12:
                best_names.append(shop.name)
        if not best_names or best_u < p["purchase_threshold"]:
            self.chosen_shop_today = None
            return
        name = (best_names[0] if len(best_names) == 1
                else self.model.random.choice(best_names))  # seeded tie-break
        shop = self.model.shop_by_name[name]
        shop.receive_visit()
        self.visit_counts[name] = self.visit_counts.get(name, 0) + 1
        self.chosen_shop_today = name
        experienced = shop.quality * (1.0 if shop.visits_today <= shop.capacity
                                      else p["crowding_factor"])
        self.update_loyalty(shop, experienced)

    # ---- Submodel: update_loyalty (called from choose_shop) ----
    def update_loyalty(self, shop, experienced_quality):
        p = self.model.p
        gain = p["loyalty_gain"] * experienced_quality / shop.quality
        self.loyalty[shop.name] = min(1.0, self.loyalty.get(shop.name, 0.0) + gain)

    # ---- Submodel: word_of_mouth (step process 4) ----
    def word_of_mouth(self):
        p = self.model.p
        if not self.neighbors or self.model.random.random() >= p["p_wom"]:
            return
        if not self.loyalty:
            return
        preferred = max(self.loyalty, key=self.loyalty.get)
        if self.loyalty[preferred] <= 0.0:
            return  # no preferred shop yet (build assumption)
        neighbor = self.model.random.choice(self.neighbors)
        neighbor.loyalty[preferred] = min(
            1.0, neighbor.loyalty.get(preferred, 0.0) + p["wom_boost"])


class ShopAgent(Agent):
    """Element 2: shop entity. Sensing (Element 4): adapt_strategy reads
    ONLY this shop's own revenue history — never another shop's state."""

    def __init__(self, model, name, pos, quality, base_price, capacity,
                 strategy, drop_threshold, food_margin):
        super().__init__(model)
        self.name = name
        self.pos = pos
        self.quality = quality
        self.base_price = base_price
        self.capacity = capacity
        self.base_capacity = capacity
        self.strategy = strategy
        self.drop_threshold = drop_threshold
        self.food_margin = food_margin
        self.price = base_price
        self.visits_today = 0
        self.revenue_this_month = 0.0
        self.revenue_last_month = None

    def receive_visit(self):
        self.visits_today += 1
        self.revenue_this_month += self.price + self.food_margin

    # ---- Submodel: adapt_strategy (every 30 steps, after collection) ----
    def adapt_strategy(self):
        p = self.model.p
        if self.revenue_last_month is not None and self.revenue_last_month > 0:
            trend = ((self.revenue_this_month - self.revenue_last_month)
                     / self.revenue_last_month)
            if trend < -self.drop_threshold:
                if self.strategy == "cut_price":
                    self.price = max(self.price * (1 - p["price_cut_pct"]),
                                     p["price_floor"])
                elif self.strategy == "reduce_hours":
                    self.capacity = max(1, int(round(self.capacity * 0.85)))
                # "hold": no action
            elif trend > p["growth_threshold"]:
                if self.strategy in ("cut_price", "hold"):
                    self.price = self.price * (1 + p["price_raise_pct"])
        self.revenue_last_month = self.revenue_this_month
        self.revenue_this_month = 0.0


class CoffeeMarketModel(Model):
    """Element 3 schedule lives in step(); Element 5 in __init__."""

    def __init__(self, scenario="baseline", n_customers=500, seed=42,
                 params=None):
        super().__init__(seed=seed)
        self.p = dict(PARAMS if params is None else params)
        self.n_customers = n_customers
        self.scenario_name = scenario  # Mesa 3.5+ reserves Model.scenario
        rng = np.random.default_rng(seed)  # numpy draws share the seed
        self.np_rng = rng

        # --- shops ---
        shop_cfgs = {k: dict(v) for k, v in BASE_SHOPS.items()}
        if scenario != "baseline":
            shop_cfgs["owner"] = dict(SCENARIOS[scenario])
        self.entry_step = int(self.p.get("entry_step", 0))
        self.shops = [ShopAgent(self, name=n, **cfg)
                      for n, cfg in shop_cfgs.items()]
        for s in self.shops:
            s.active = not (s.name == "owner" and self.entry_step > 0)
        self.shop_by_name = {s.name: s for s in self.shops}

        # --- customers: density-weighted placement (Element 5) ---
        n_clustered = int(0.75 * n_customers)
        cx, cy = TRANSIT_CENTER
        xs = np.clip(rng.normal(cx, 6, n_clustered).round(), 0, GRID_W - 1)
        ys = np.clip(rng.normal(cy, 6, n_clustered).round(), 0, GRID_H - 1)
        ux = rng.integers(0, GRID_W, n_customers - n_clustered)
        uy = rng.integers(0, GRID_H, n_customers - n_clustered)
        pos = np.column_stack([np.concatenate([xs, ux]),
                               np.concatenate([ys, uy])]).astype(int)

        income = rng.choice(["low", "mid", "high"], n_customers,
                            p=[0.3, 0.5, 0.2])
        psens = {"low": 0.7, "mid": 0.5, "high": 0.2}
        qlo, qhi = self.p.get("qpref_bounds", (0.3, 0.9))
        qpref = np.clip(rng.uniform(qlo, qhi, n_customers), 0.0, 1.0)
        maxd_mean = self.p.get("maxd_mean", 8.0)
        mu = np.log(maxd_mean) - 0.5 ** 2 / 2  # lognormal
        maxd = rng.lognormal(mu, 0.5, n_customers)

        self.customers = [
            CustomerAgent(self, pos=(int(x), int(y)), income_level=inc,
                          quality_pref=float(q),
                          price_sensitivity=psens[inc],
                          max_distance=float(m))
            for (x, y), inc, q, m in zip(pos, income, qpref, maxd)]

        # precompute static distances and word-of-mouth neighbor lists
        for c in self.customers:
            c.loyalty = {s.name: 0.0 for s in self.shops}
            c.distances = {s.name: float(np.hypot(c.pos[0] - s.pos[0],
                                                  c.pos[1] - s.pos[1]))
                           for s in self.shops}
        r = self.p["wom_radius"]
        buckets = {}
        for c in self.customers:
            buckets.setdefault(c.pos, []).append(c)
        for c in self.customers:
            nb = []
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    for other in buckets.get((c.pos[0] + dx, c.pos[1] + dy), []):
                        if other is not c:
                            nb.append(other)
            c.neighbors = nb

        # --- Element 4, Observation -> DataCollector ---
        def share_of(name):
            return lambda m: (m.shop_by_name[name].visits_today
                              / max(1, m.purchases_today)
                              if name in m.shop_by_name else np.nan)
        reporters = {"skip_count": lambda m: m.n_customers - m.purchases_today,
                     "mean_experienced_quality": lambda m: m.mean_experienced_quality}
        for n in ["owner", "chain", "artisan"]:
            reporters[f"share_{n}"] = share_of(n)
            reporters[f"price_{n}"] = (lambda m, n=n:
                                       m.shop_by_name[n].price
                                       if n in m.shop_by_name else np.nan)
            reporters[f"visits_{n}"] = (lambda m, n=n:
                                        m.shop_by_name[n].visits_today
                                        if n in m.shop_by_name else np.nan)
        self.datacollector = DataCollector(model_reporters=reporters)

        self.purchases_today = 0
        self.mean_experienced_quality = np.nan
        self.trace_ids = set()
        self.trace_log = []

    # ---- Element 3: the per-step schedule, in declared order ----
    def step(self):
        # 0. delayed entry (spec-variant probe): activate owner shop
        if self.entry_step and self.steps == self.entry_step:
            for s in self.shops:
                if s.name == "owner":
                    s.active = True
        # 1. reset_daily_counters
        for s in self.shops:
            s.visits_today = 0
        # 2. decay_loyalty
        for c in self.customers:
            c.decay_loyalty()
        # 3. choose_shop (random order, reshuffled each step)
        order = list(self.customers)
        self.random.shuffle(order)
        for c in order:
            c.choose_shop()
            if id(c) in self.trace_ids:
                self._record_trace(c)
        # 4. word_of_mouth (random order)
        self.random.shuffle(order)
        for c in order:
            c.word_of_mouth()
        # bookkeeping for observation
        self.purchases_today = sum(s.visits_today for s in self.shops)
        qs = [self.shop_by_name[c.chosen_shop_today].quality
              for c in self.customers if c.chosen_shop_today]
        self.mean_experienced_quality = float(np.mean(qs)) if qs else np.nan
        # 5. record_observations
        self.datacollector.collect(self)
        # 6. monthly adaptation, after collection
        if self.steps % ADAPT_INTERVAL == 0:
            for s in self.shops:
                if not s.active:
                    continue
                if (s.name == "owner" and self.entry_step
                        and self.steps - self.entry_step + 1 < ADAPT_INTERVAL):
                    # opened partway through this month: discard the partial
                    # month so it never becomes a comparison baseline
                    s.revenue_this_month = 0.0
                    continue
                s.adapt_strategy()

    def _record_trace(self, c):
        self.trace_log.append(dict(
            step=self.steps, agent=id(c), pos=c.pos,
            quality_pref=round(c.quality_pref, 3),
            price_sensitivity=c.price_sensitivity,
            choice=c.chosen_shop_today,
            loyalty={k: round(v, 4) for k, v in c.loyalty.items()}))


# --------------------------------------------------------------------------
# Section 8: simulation experiments
# --------------------------------------------------------------------------
def run_replication(scenario, seed, n_customers=500, steps=STEPS_PER_RUN,
                    params=None):
    m = CoffeeMarketModel(scenario, n_customers=n_customers, seed=seed,
                          params=params)
    for _ in range(steps):
        m.step()
    df = m.datacollector.get_model_vars_dataframe()
    summary = {"scenario": scenario, "seed": seed}
    for s in m.shops:
        last30 = df[f"share_{s.name}"].tail(30)
        summary[f"share12_{s.name}"] = float(last30.mean())
        summary[f"final_price_{s.name}"] = s.price
        summary[f"price_war_{s.name}"] = bool(
            (df[f"price_{s.name}"] < 0.9 * s.base_price).any())
        total = sum(c.visit_counts.get(s.name, 0) for c in m.customers)
        repeat = sum(max(0, c.visit_counts.get(s.name, 0) - 1)
                     for c in m.customers)
        summary[f"repeat_frac_{s.name}"] = repeat / total if total else np.nan
    # Price war: at least two shops cut price, their first cuts fall within
    # 60 days of each other, and a price is 10% or more below its base.
    # The per-shop price_war_ columns are the single-shop 90% test.
    first_cuts = []
    for s in m.shops:
        cuts = np.flatnonzero(np.diff(df[f"price_{s.name}"].values) < 0)
        if len(cuts):
            first_cuts.append(int(cuts[0]))
    first_cuts.sort()
    close = any(b - a <= 60 for a, b in zip(first_cuts, first_cuts[1:]))
    deep = any((df[f"price_{s.name}"] <= 0.9 * s.base_price + 1e-9).any()
               for s in m.shops)
    summary["price_war_any"] = bool(close and deep)
    summary["total_revenue"] = float(
        sum((df[f"visits_{s.name}"]
             * (df[f"price_{s.name}"] + s.food_margin)).sum()
            for s in m.shops if not df[f"visits_{s.name}"].isna().all()))
    # spatial: dominant loyalty per customer (for heatmap)
    spatial = [(c.pos[0], c.pos[1],
                max(c.loyalty, key=c.loyalty.get)
                if max(c.loyalty.values()) > 0 else "none")
               for c in m.customers]
    return df, summary, spatial


def run_scenario(scenario, n_replications=30, base_seed=42, **kw):
    out = [run_replication(scenario, base_seed + i, **kw)
           for i in range(n_replications)]
    dfs = [o[0] for o in out]
    summaries = pd.DataFrame([o[1] for o in out])
    spatials = [o[2] for o in out]
    return dfs, summaries, spatials
