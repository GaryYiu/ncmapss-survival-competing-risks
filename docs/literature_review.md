#### Survival analysis and censoring

- Survival analysis models the time T until an event.
- Censoring is the defining feature. When observation ends before the event, T is only known to exceed the observed time.
  - Dropping censored subjects biases results toward early events.
  - Treating their observed time as an event time biases them the other way.
- Survival function: S(t) = P(T > t).
- Kaplan-Meier (1958):
  - The estimate is multiplied at each event time by the fraction of at-risk subjects who did not fail.
  - Censored subjects leave the risk set at their censoring time without causing a step.
- Log-rank test compares survival curves by comparing observed with expected events.
- Hazard function h(t): the instantaneous event rate at t, given survival to t.
- Cox (1972) proportional hazards: h(t | x) = h_0(t) exp(x'β).
  - The baseline hazard is left unspecified.
  - Coefficients come from a partial likelihood that uses only the ordering of event times.
  - exp(β_j) is the hazard ratio for a one-unit rise in covariate j.
- Proportional-hazards check: scaled Schoenfeld residuals (Schoenfeld 1982). A trend against time means a time-varying effect. Grambsch and Therneau (1994) give the standard test.
- Weibull AFT model: log T = μ + x'γ + σW.
  - Covariates multiply the time scale, not the hazard.
  - The distribution is fully specified, so it gives a complete surviva which a prediction tool needs (Collett 2015; Kleinbaum and Klein 2012).

#### Competing risks

- Competing causes: failing from one cause removes the subject from the
- Cause-specific hazard h_k(t):
  - the failure rate from cause k among subjects still at risk
  - estimated by treating other causes as censored
  - answers what drives cause k
- Cumulative incidence function CIF_k(t) = P(T ≤ t, cause = k):
  - the probability of failing from cause k by t, with the other causes
  - not 1 minus the cause-specific Kaplan-Meier curve, which overstates the probability
- Estimator and test: Aalen-Johansen (1978) and Gray (1988).
- The link: CIF_k(t) = ∫₀ᵗ S(u) h_k(u) du, with S the overall survival. A cause-specific model for every cause lets you rebuild the CIF.
- Fine-Gray (1999): regresses on the CIF through the subdistribution ha failed from other causes in the risk set.
- When to use which (Austin, Lee and Fine 2016; Putter, Fiocco and Geskus 2007):
  - cause-specific hazards for aetiology questions
  - cumulative incidence for prediction and decisions
- This report uses both:
  - cause-specific Cox models to find what drives each failure mode
  - the CIF, built from cause-specific parametric fits and checked againtenance decision

#### Landmarking, small samples and validation

- Leakage risk: a sensor value recorded just before failure "knows" fai
- Landmarking (van Houwelingen 2007):
  - fix a landmark time L
  - use only information available at L
  - model survival after L among subjects still at risk
  - this gives one row per subject and an honest question: given what is known at L, what happens next
- Choosing L trades information (later landmarks see more degradation) ects still at risk.
- Events limit precision, not observations. Peduzzi et al. (1996) recommend about ten events per estimated coefficient.
- Remedies for few events:
  - fewer coefficients, for example by combining correlated predictors into a few principal components
  - penalised estimation, which shrinks coefficients toward zero and trty (Harrell 2015)
- Bootstrap validation (Harrell 2015):
  - apparent performance on training data is optimistic
  - estimate the optimism by refitting on bootstrap resamples
  - corrected performance = apparent value − mean optimism
- Percentile bootstrap interval for coefficients: Efron and Tibshirani (1993).
- Resample the independent unit, here the engine, not the sensor readin
- Concordance index (Harrell et al. 1996):
  - the proportion of comparable pairs where the higher-risk subject fa
  - 0.5 means random ranking, 1 means perfect

#### Machine-learning survival models

- Random survival forests (Ishwaran et al. 2008) adapt random forests to censored data.
  - Each tree splits on the covariate and cut-point that maximise the lchild nodes.
  - The ensemble predicts a cumulative hazard by averaging over trees.
- Strengths: no proportional-hazards assumption, and interactions are c
- Costs: less interpretable, and in small samples they tend to over-fit, so validation must check for it.