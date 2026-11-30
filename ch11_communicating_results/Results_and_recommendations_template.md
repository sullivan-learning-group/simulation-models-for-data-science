# Template: Results and Recommendations

## Purpose

This template captures the structured output of a completed simulation. It
serves two roles: it's the source document for your results report, and it's the
input you feed to an LLM when generating decision briefs in different risk
framings.

Fill in each section with the outputs from your validated simulation. Be
specific with numbers, scenarios, and confidence levels. Vague inputs produce
vague briefs.

The examples describe an invented warehouse project. Their numbers come from a
small simulation, not from a real warehouse, and they agree with each other.

---

## How to Use This Template

1. Complete each section below after your simulation is validated.
2. Replace the placeholder text in brackets with your actual simulation outputs.
3. For the LLM-assisted workflow described in Chapter 11: copy the completed
   template into a prompt and ask the LLM to generate a decision brief, a
   results report, or both. You can also request specific risk framings
   (risk-averse, risk-neutral, risk-tolerant) and the LLM will adjust the
   recommendations accordingly.

### Example prompt for generating a decision brief:

```
Using the following template outputs, draft a one-page decision brief
with a risk-averse framing. Include: one sentence on the problem, one
paragraph on the key finding, two sentences on the recommendation, and
one visualization description. Add a confidence statement.

[Paste completed template here]
```

### Example prompt for generating a results report:

```
Using the following template outputs, draft a results report with
these sections: executive summary, business context, results, scenarios,
risk assessment, and recommendations. Include three to five visualization
descriptions. Add a limitations and caveats section.

[Paste completed template here]
```

### Example prompt for generating three risk framings:

```
Using the following template outputs, generate three versions of a
two-sentence recommendation:
1. Risk-averse framing (prioritize protecting against worst case)
2. Risk-neutral framing (prioritize expected value)
3. Risk-tolerant framing (prioritize upside potential)

[Paste completed template here]
```

---

## Section 1: Executive Summary

Provide a concise overview that can stand on its own. This section maps directly
to the decision brief described in Chapter 11.

**Business question investigated:**
[State the specific question this simulation was built to answer. Example: "What
is the probability that labor savings from rebalancing the pick zones will pay
back the $1.2M implementation cost within 24 months?"]

**Key finding (one paragraph):**
[Summarize the primary result in business terms, not statistical terms. Lead
with the outcome that matters to the decision maker. Example: "Rebalancing the
pick zones raises throughput by 23% in the median run and saves about $810K a
year in labor costs. In 96% of the simulated runs, the $1.2M cost is recovered
within 24 months, and the median payback is about 18 months."]

**Recommended action (two to three sentences):**
[State what you recommend and why. Tie the recommendation to a specific scenario
or probability. Example: "We recommend proceeding with a two-week pilot in Zone
3, which handles 35% of daily volume. Pilot results will check the simulation's
throughput projections before committing to the full $1.2M rollout."]

**Confidence level:** [High / Medium / Low]
**Basis for confidence:** [Example: "High confidence based on 18 months of
historical pick-rate data, validated against three independent time periods with
mean absolute percentage error below 6%."]

---

## Section 2: Business Context

Provide the background a reader needs to understand why this simulation was
conducted and what decisions it informs.

**Business problem:**
[Describe the problem in operational or financial terms. What is happening (or
might happen) that motivated this analysis? Example: "Current pick zone
allocation was designed for the product mix of a few years ago. SKU distribution
has shifted toward high-velocity items concentrated in Zone 3, creating
bottlenecks that increase average pick time by 18 seconds per order."]

**Decision to be made:**
[What specific decision does this simulation inform? Example: "Whether to invest
$1.2M in pick zone rebalancing, and if so, which rebalancing strategy to
implement."]

**Stakeholders:**
[Who will use these results and what do they need from them?]

- [Role 1]: [What they need. Example: "VP Operations: Go/no-go decision on the
  investment"]
- [Role 2]: [What they need. Example: "Warehouse managers: Implementation
  sequencing across zones"]
- [Role 3]: [What they need. Example: "Finance: Payback period and budget
  impact"]

**Constraints and boundaries:**
[What limits apply to the decision? Budget caps, timeline requirements,
regulatory constraints, resource limitations. Example: "Implementation must not
reduce throughput below 85% of current levels during transition. The capital
budget ceiling is $1.5M for the fiscal year."]

---

## Section 3: Simulation Design Summary

Provide enough detail for a technical reviewer to understand the approach
without repeating the full specification.

**Simulation type:** [Monte Carlo / Discrete Event / Agent-Based / System
Dynamics. If the model runs as a digital shadow or digital twin, say so here.]

**Key input variables and distributions:**

[List each uncertain input, with its distribution, its parameters, and the data
behind it.]

- [Example: Throughput gain from rebalancing. Lognormal, median 23%, log
  standard deviation 0.12. Pilot data and 18 months of pick-rate records.]
- [Example: Change in annual order volume. Normal, mean 0%, standard deviation
  6%. 24 months of order records.]
- [Example: Annual worker turnover. Normal, mean 18%, standard deviation 5
  points. Human resources records.]

**Random seed:** [Example: 42]

**Number of runs:** [State the number of Monte Carlo iterations, or the number
of replications for a discrete event or agent-based model. Example: 10,000
replications]

**Convergence:** [For models with randomness, say what you checked and what you
found, for both the mean and the tail percentiles. Example: "Across 200
seeds of 10,000 replications, the mean savings stayed within 0.6% of its average
and the 5th and 95th percentiles within 1.3%." Write "Not applicable" for a
system dynamics model with no random inputs.]

**Uncertainty in the estimates:** [Example: "The 95% confidence interval for the
probability of payback within 24 months is 96% plus or minus 0.4 percentage
points." This describes the simulation's precision, not the range of outcomes.]

**Key assumptions:**

- [Example: Worker productivity is independent across zones]
- [Example: Order arrival patterns remain consistent with historical data]
- [Example: Budgeted headcount stays the same. Turnover is modeled, and the
  worst case tests it.]

**Validation summary:** [Brief reference to your validation results. Example:
"Model validated against Q3 2025 actuals, with a mean absolute percentage error
of 3.8% on daily throughput and 5.2% on labor hours. See the validation report
for details."]

---

## Section 4: Results

Present the primary simulation outputs. Use business metrics, not just
statistical measures.

**Primary output metric:** [Example: Annual labor cost savings from pick zone
rebalancing]

**Summary statistics:**

[List the statistics that matter for the decision.]

- Mean: [Example: $820K annual savings]
- Median: [Example: $810K annual savings]
- 5th percentile: [Example: $620K annual savings]
- 95th percentile: [Example: $1.07M annual savings]
- Probability of exceeding [threshold]: [Example: 96% probability of savings
  above $600K a year, which pays back $1.2M in 24 months]

**Key visualizations (describe each; attach files separately):**

1. [Example: "Histogram of annual savings with a line at the $600K threshold.
   96% of simulated outcomes exceed it. See Figure X."]
2. [Example: "Tornado diagram showing pick-rate gains and order volume as the
   two largest drivers of savings uncertainty. See Figure X."]
3. [Example: "CDF of payback period showing a 96% probability of payback within
   24 months. See Figure X."]

**Secondary findings:**
[Results that weren't the primary question but are worth noting. Example: "The
simulation also revealed that Zone 4 operates at only 62% capacity under the
proposed rebalancing, suggesting an opportunity to consolidate Zones 4 and 5 in
a future phase."]

---

## Section 5: Scenario Analysis

Present the three standard scenarios with concrete business metrics for each.
This section feeds directly into the scenario narrative described in Chapter 11.
The expected case below is the median of each metric. For savings and
throughput, the best case is the 95th percentile and the worst case is the 5th.
For payback, where smaller is better, reverse them.

### Best Case Scenario

**Conditions:** [What goes right. Example: "Order volume grows, worker turnover
falls, and throughput gains exceed the median."]

**Key metrics:**

- Annual savings: [Example: $1.07M]
- Payback period: [Example: 13.5 months]
- Throughput improvement: [Example: 28%]

**Probability of this scenario or better:** [Example: 5%]

### Expected Case Scenario

**Conditions:** [Baseline assumptions hold. Example: "Order volume flat, worker
turnover near 18%, current SKU trends continue."]

**Key metrics:**

- Annual savings: [Example: $810K]
- Payback period: [Example: 18 months]
- Throughput improvement: [Example: 23%]

**Probability of this scenario or better:** [Example: 50%]

### Worst Case Scenario

**Conditions:** [What goes wrong. Example: "Order volume falls, worker turnover
rises above 25%, and throughput gains fall below the median."]

**Key metrics:**

- Annual savings: [Example: $620K]
- Payback period: [Example: 23 months]
- Throughput improvement: [Example: 19%]

**Probability of this scenario or worse:** [Example: 5%]

---

## Section 6: Risk Assessment

Identify and quantify the key risks surfaced by the simulation.

**Top risks ranked by impact (from sensitivity analysis):**

[List each risk with its effect on the primary metric and a mitigation. Example
impacts below are for a change in one driver, with the others at their median.]

1. [Example: Smaller throughput gain. With the other drivers at their medians,
   savings fall from $816K to $700K at the 10th percentile of the gain.
   Mitigation: pilot before full rollout.]
2. [Example: Order volume decline. Each 5% drop reduces savings by about $65K.
   Mitigation: phased implementation tied to volume triggers.]
3. [Example: Worker turnover. Each 10-point rise reduces savings by about $92K.
   Mitigation: retention bonuses during the transition period.]

**Tail risk:** [Describe the worst outcomes in the distribution and their
business consequences. Example: "In about 4% of runs, savings fall below $600K a
year and payback takes longer than 24 months. These runs tend to combine low
throughput gains, lower order volume, and high turnover."]

**What would change the recommendation:**
[Identify the conditions under which you'd recommend a different course of
action. Example: "If order volume falls below 106 orders/hour (a 17% decline
from 127), the median payback period extends beyond 24 months and we would
recommend deferring the investment."]

---

## Section 7: Recommendations

Provide actionable recommendations tied to the simulation results. Structure
these so an LLM can reframe them for different risk tolerances.

**Primary recommendation:**
[Example: "Proceed with a two-week pilot in Zone 3. Zone 3 handles 35% of daily
volume and is where the current bottleneck sits, so it has the most to gain.
Pilot cost is approximately $45K, providing a low-risk validation of the
simulation's throughput projections before committing to the full rollout."]

**Implementation sequence:**

1. [Example: "Weeks 1-2: Pilot in Zone 3, measure actual vs. simulated pick
   rates"]
2. [Example: "Week 3: Analyze pilot results, calibrate simulation if needed"]
3. [Example: "Weeks 4-8: Roll out to Zones 1 and 2 if pilot confirms
   projections"]
4. [Example: "Weeks 9-12: Assess Zones 4-5 consolidation opportunity"]

**Decision triggers:**
[Define the criteria that should trigger specific actions, and leave no gaps
between them. Example: "If the pilot's throughput improvement is 18% or more,
proceed with full rollout. If it is between 15% and 18%, extend the pilot by two
weeks. If it is below 15%, pause and recalibrate the model before continuing."]

**Risk-framed alternatives:**

- **Risk-averse recommendation:** [Example: "Run the pilot in Zone 3 only. Do
  not commit to full rollout until pilot data confirms at least an 18%
  improvement. Budget $45K for the pilot only."]
- **Risk-neutral recommendation:** [Example: "Run the pilot in Zone 3 and begin
  planning the Zone 1-2 rollout in parallel. Commit to full implementation if
  the pilot shows at least a 15% improvement. Budget $1.2M with $300K
  contingency, for a total at the $1.5M ceiling."]
- **Risk-tolerant recommendation:** [Example: "Proceed directly to full
  implementation across all zones. The 96% probability of payback within 24
  months justifies the investment without a pilot. Budget $1.2M."]

---

## Section 8: Limitations and Caveats

Be transparent about what the simulation does not capture. This section builds
trust.

**Model limitations:**

- [Example: "The simulation assumes worker productivity is independent across
  zones. In practice, morale effects from rebalancing could temporarily reduce
  productivity."]
- [Example: "Seasonal demand patterns were modeled using only 18 months of data.
  A longer history might reveal additional cyclical effects."]
- [Example: "The model does not account for equipment downtime during zone
  reconfiguration."]

**Data limitations:**

- [Example: "Pick rate data before March 2024 used a different tracking
  methodology and was excluded from calibration."]
- [Example: "Order arrival data does not distinguish between standard and
  expedited orders, which have different pick time profiles."]

**What this simulation does not address:**
[Explicitly scope what's out of bounds. Example: "This simulation models
throughput and labor cost impacts only. It does not model customer satisfaction
effects, worker safety incidents, or long-term maintenance costs of the new zone
configuration."]

---

## Metadata

- Simulation model version: [Example: v2.3.1, commit abc1234]
- Completed by: [Name and role]
- Date completed: [YYYY-MM-DD]
- Model specification: [Location or reference]
- Validation report: [Location or reference]
- Dashboard location: [URL or file path to interactive dashboard, if applicable]
- Code repository: [URL or file path to simulation code]
