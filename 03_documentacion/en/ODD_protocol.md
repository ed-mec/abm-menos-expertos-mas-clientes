# ODD protocol — Network organization model with three provider-entry rules

Model implementation: `02_modelo/modelo_abm.py` (Python 3, NumPy). Format: ODD (Grimm et al., 2020). Time step: 1 month; reference horizon: 60 months.

## 1. Purpose and patterns

**Purpose.** To explore, as a simulation experiment, how three provider-entry rules (A universal entry, B fixed expert core, C entry conditioned on competence and demand) and their four components (supply control, candidate selection, training length and certification threshold) affect the operational and economic sustainability of an intermediated service network when demand is finite and each provider's capacity is limited. The model is **not** calibrated with empirical data and is not applied to a specific organization.

**Reference patterns (qualitative checks, `04_datos/crudos/verificacion_patrones.csv`).** (i) Quality improves with experience; (ii) quality deteriorates under overload; (iii) more referrals lead to more customers; (iv) under C, more demand pressure leads to more provider entries; (v) a small supply produces overload and an excessive supply produces under-utilization; (vi) median income falls when demand is fragmented among too many providers.

## 2. Entities, state variables and scales

- **People** (N = 500): role (potential customer, customer, referrer, apprentice, expert provider, inactive), monthly need frequency (bounded Beta, mean 0.35 × demand level), willingness to pay (U[90, 220]), waiting tolerance (0, 1 or 2 months; p = 0.3/0.4/0.3), initial competence (Beta, mean 0.35, sd 0.12), interest in becoming a provider (Bernoulli 0.15), potential capacity, satisfaction, current provider, number of service experiences, month of the last referral.
- **Providers**: the initial providers (K0 = 12 by default) are agents in addition to the 500 people; the others are converted people. Variables: competence, experience (accumulated services), capacity (6–10 services per month), reputation, income, overload and under-utilization streaks, exit cause.
- **Apprentices**: sub-state (in training / certified and waiting), training length, certified competence.
- **Platform (organization)**: price (100), fee (20%), training expenditure (100 per apprentice-month), reward per converted referral (25), operating margin.
- **Environment**: finite market; no spatial structure and no explicit network topology (every customer can choose among all active providers through the platform); discrete time.

## 3. Process overview and scheduling

Order of events each month (identical under all rules): (1) need generation; (2) purchase decision; (3) provider choice in waves (5 waves); (4) service up to capacity (oldest request first), waiting and abandonment; (5) effective quality and satisfaction; (6) reputation and experience; (7) customer churn; (8) referrals; (9) organic adoption and reactivation; (10) provider income and exit; (11) apprentice progress, certification and admission (entry rule); (12) acceptance of new apprentices (entry rule); (13) platform economics and recording. Updates are synchronous within each step.

## 4. Design concepts

- **Basic principles.** Finite capacity and finite demand; learning by doing; satisfaction feedback to repurchase, referrals and churn; provider exit driven by insufficient income or overload.
- **Emergence.** Utilization, waiting, effective quality, provider turnover, income concentration and the number of customers per provider are not imposed; they emerge.
- **Adaptation.** Customers choose a provider by utility (reputation, availability, expected waiting, continuity); providers leave according to their exit risk; under the demand-conditioned supply control the platform opens or closes positions according to demand pressure.
- **Objectives.** Customers: implicit utility maximization. Providers and platform: no explicit optimization (the entry rule is exogenous).
- **Learning.** Provider quality grows with ln(1 + accumulated services).
- **Prediction.** Customers use expected waiting (current queue / capacity). The demand-conditioned rule uses 3-month moving averages.
- **Sensing.** Customers perceive the reputation and queue of every active provider; the demand-conditioned rule perceives utilization, unserved demand and margin over the last three complete months.
- **Interaction.** Indirect, through competition for capacity and through reputation; referrers activate potential customers.
- **Stochasticity.** All randomness comes from uniform matrices pre-generated per event type from the seed (common random numbers): all rules and configurations share the population, needs and per-agent draws.
- **Collectives.** None.
- **Observation.** Monthly system series; per-run summary (last 12 months for steady-state indicators); provider-month records and customer events; role transitions with their causes.

## 5. Initialization

35% of people start as customers (satisfaction 0.6) and the rest as potential customers. K0 = 12 expert providers (competence Beta with mean 0.70 and sd 0.08; experience Poisson(80); initial reputation = competence). Under the fixed core, the target size is K0. Seeds: 1000–1099 (main and factorial experiments), 2000–2039 (provider share), 3000–3019 (sensitivity).

## 6. Input data

No external time series are used. Parameters are listed in `03_documentacion/en/parameter_dictionary.csv` (Table S3).

## 7. Submodels

**Need and purchase.** A customer (role 1, 2 or 3) has a need with probability p_i. The customer buys with probability 0.9 without previous experience and 0.25 + 0.75·satisfaction otherwise.

**Provider choice.** Utility u_ij = α·rep_j + β·avail_j − γ·wait_j + δ·1[j is the current provider], with wait_j = (queue_j + assigned_j)/cap_j and avail_j = clip(1 − wait_j, 0, 1); softmax choice (temperature 0.5) among all active providers (α = 3, β = 1, γ = 1, δ = 1.5).

**Service.** Each provider serves up to its capacity, oldest request first. Unserved requests age by one month and are abandoned when their age exceeds the customer's tolerance.

**Effective quality.** q_j = clip(c_j + s·(1 − c_j) + λ·ln(1 + exp_j) − κ·max(0, load_j − 1), 0, 1), with load_j = assigned requests / capacity. Simple service: s = 0.5, λ = 0.015, κ = 0.35; complex service: s = 0, λ = 0.03, κ = 0.70.

**Satisfaction.** S = clip(q − 0.35·wait/(tol + 1) − 0.10·min(1.5, price/WTP) − e·max(0, q_req − q), 0, 1), updated exponentially (η = 0.5). An abandoned request counts as an event with S = 0. Error cost e: 0.5 (simple), 2.0 (complex); expected quality q_req: 0.55 / 0.70. For reporting, satisfaction is converted to a 1–5 scale as 1 + 4·S.

**Reputation.** rep ← 0.8·rep + 0.2·mean quality delivered in the month; initial reputation of a new provider = 0.5.

**Customer churn.** Monthly risk = 0.005 + 0.10·max(0, (0.55 − sat)/0.55) + 0.25·[abandoned a request this month].

**Referrals.** p_ref = 0.10·max(0, (sat − 0.5)/0.5) for customers with experience; each referral converts a potential customer with probability 0.5 and costs 25. Referrer → customer after 3 months without referring. Organic adoption: 0.6% of potential customers per month. Reactivation: 2% of inactive people per month (former providers excluded).

**Provider exit.** p_sub = h_sub·gap·min(1, streak_sub/6), p_over = h_over·min(1, streak_over/6)·min(1, max(0, load_3m − 1)), p_base = 0.004, with gap = max(0, (320 − income_3m)/320); a month counts as under-utilized if utilization < 0.35 and as overloaded if load > 1.2. A single uniform draw per provider-month decides the exit cause.

**Provider entry: four components.** Interested people (15%) apply with monthly probability 0.15. The rules are combinations of four components, which can be set individually through the parameters `gate`, `seleccion`, `entren` and `umbral` (Table S5):

- **Supply control (`gate`).** Open (A): every candidate is accepted into training and every certified apprentice is admitted. Fixed core (B): places = K0 − active providers − apprentices − certified apprentices waiting; admission only below K0. Demand-conditioned (C): places are opened only if, over the last three complete months, utilization ≥ 0.80, unserved demand ≥ 0.05 (queue plus abandonment over requests in play) and operating margin ≥ 0; places = clip(⌈excess/8⌉, 1, 3) − apprentices; admission after certification requires the same conditions (maximum wait of 6 months).
- **Selection (`seleccion`).** Order of application, or highest initial competence first. Under open supply control every candidate is accepted, so selection has no effect.
- **Training length (`entren`).** Short (35% of the standard, rounded up) or standard (3 months for simple services, 8 for complex services).
- **Certification threshold (`umbral`).** Certified competence c = c0 + g·min(1, training months/T_req)·(1 − c0), with g = 0.5; certification compares c + U(−0.05, 0.05) noise with the threshold (0.25 or 0.55).

Rule A = (open, order of application, short, 0.25); rule B = (fixed core, competence, standard, 0.55); rule C = (demand-conditioned, competence, standard, 0.55).

**Economics.** Provider income = services × 80; platform revenue = services × 20; margin = platform revenue − training − referral rewards.

## 8. Main assumptions and limitations (summary)

Parameters are model assumptions (not empirical); apprentices consume while in training and providers do not; inactive customers are reactivated with low probability; customer choice considers all providers; the initial reputation of a new provider is neutral (varied in the sensitivity analysis); the market is finite, with no dynamic prices and no explicit network structure.

## Reference

Grimm, V., Railsback, S. F., Vincenot, C. E., Berger, U., Gallagher, C., DeAngelis, D. L., et al. (2020). The ODD protocol for describing agent-based and other simulation models: A second update to improve clarity, replication, and structural realism. *Journal of Artificial Societies and Social Simulation, 23*(2), 7.
