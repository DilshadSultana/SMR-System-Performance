# A transparent constraint-attribution study of load-following dispatch in a BWRX-300-referenced unit

**Technical manuscript draft · Version 1.2.0 · 28 December 2026**  
**Author:** Dilshad Sultana

## Abstract

Minimum stable output and power-ramp limits constrain the electrical trajectories that an online nuclear generating unit can deliver. These effects are often varied together in simplified scenario comparisons, making their individual contributions difficult to distinguish. This study develops and verifies a transparent, causal discrete-time dispatch tracker for one 300 MWe BWRX-300-referenced unit. Two deterministic 24-hour profiles are used as stress inputs, and controlled one-factor experiments isolate the effects of minimum output and ramp rate. The study also represents two public descriptions of BWRX-300 manoeuvring capability: a uniform 0.5% of rated power per minute summary and a more detailed, piecewise interpretation of the published control-rod-drive manoeuvring limits, mapped onto net electrical output as an explicit reduced-order assumption (0.5%/min from 50–90% and 2%/min from 90–100%). For the steeper synthetic profile, increasing the minimum output from 30% to 60% at a fixed 1%/min ramp increases RMSE from 7.29 to 44.70 MW and daily target overproduction from 23.21 to 715.69 MWh. At a fixed 50% minimum, increasing the symmetric ramp from 0.25%/min to 3%/min reduces RMSE from 36.83 to 26.68 MW, after which the result plateaus. The software is verified against analytical step-response, piecewise travel-time and metric benchmarks. A directional perturbation further demonstrates how independent upward and downward limits affect shortfall and overproduction. No BWRX-300 plant operating data are used; therefore, the model is not empirically validated and the synthetic results are not plant-performance predictions.

**Keywords:** small modular reactor; BWRX-300; load following; minimum stable output; ramp rate; dispatch tracking; model verification; reproducibility

---

## 1. Introduction

The ability of a nuclear generating unit to vary electrical output is shaped by more than its nominal rating. Minimum operating output, allowable power-change rates, plant configuration and the mechanism used to change net electrical output all affect the trajectory that can be delivered. Reviews of small modular reactor (SMR) load following describe a broad set of operational modes, including planned manoeuvring, frequency response, coordinated reactor–turbine control, multi-module operation and indirect flexibility through cogeneration [1, 3]. Reviews of reactor kinetics and control also show that load-following models range from simplified response representations to models incorporating reactivity feedback and reactor dynamics; they emphasise the need for explicit assumptions, defined inputs and reproducible numerical results [2].

Recent studies demonstrate the range of modelling approaches. Masotti et al. developed a dynamic SMR and balance-of-plant model for conventional and cogeneration-assisted load following [4]. Wang et al. combined an SMR dynamic model with an optimisation framework for nuclear-renewable integrated energy systems [5]. These studies address system and plant dynamics at a much greater level of detail than the reduced-order tracker used here. The present model is not intended to reproduce their capabilities or substitute for a reactor simulator.

The narrower problem considered here is attribution: when a requested electrical-output trajectory is not followed, how much of the discrepancy is associated with the minimum-output floor, and how much with a finite ramp rate? If a set of cases changes both the floor and the ramp rate simultaneously, the effect of either variable cannot be isolated from that comparison alone. A controlled one-factor design is therefore used alongside a small BWRX-300-referenced case study.

The specific objectives are to:

1. implement a causal tracker with independent upward and downward ramp limits;
2. represent power-dependent ramp-rate bands without averaging across band transitions;
3. retain and compare two publicly reported BWRX-300 manoeuvring descriptions rather than silently choosing one;
4. isolate the effect of minimum output and ramp rate through controlled comparisons;
5. quantify sensitivity to initial output and analyst-selected parameter ranges; and
6. verify code behaviour against independent analytical benchmarks while stating clearly what evidence is and is not validation.

The contribution is a reproducible engineering case study and software artifact. No claim is made that the algorithm itself is novel or that the results establish the load-following capability of an operating BWRX-300.

## 2. Reference unit and parameter basis

The model uses a 300 MWe net electrical rating and an 870 MWth rated thermal-power reference for the BWRX-300. The corresponding rated-point electric-to-thermal ratio is

η₀ = 300 / 870 = 0.34483 (34.48%).

This is a derived rated-point ratio, not a part-load efficiency curve.

The GE Hitachi Nuclear Energy BWRX-300 General Description, Revision J, Section 3.2, describes fine-motion control-rod-drive (CRD) power manoeuvring limits of 0.5% of rated power per minute for manoeuvres between 50% and 90%, and 2%/min for changes between 90% and 100% [6]. These are CRD manoeuvring limits; they do not, by themselves, establish the net electrical-output ramp capability of the complete plant. For the reduced-order dispatch study, the published values are mapped onto a net-electrical-output envelope as an explicit modelling assumption. The mapping is not a vendor-supplied net-output controller specification and is not validated against plant response. In absolute terms for a 300 MWe rating, the mapped rates correspond to 1.5 MWe/min and 6 MWe/min, respectively. Treating them as two contiguous bands gives a modelled 50% to 100% rise time of

t₅₀→₉₀ = 120 MWe / 1.5 MWe/min = 80 min.

t₉₀→₁₀₀ = 30 MWe / 6 MWe/min = 5 min.

for a total of 85 minutes under the piecewise interpretation.

The same Revision J document, Section 16.1, separately describes daily 50–100% load following at 0.5%/min. The IAEA ARIS BWRX-300 data sheet also lists a 50–100% load-following range at 0.5%/min [7]. A uniform 0.5%/min change from 50% to 100% corresponds to 100 minutes. Section 3.2 and Section 16.1 describe different operating contexts and levels of detail; they are not treated as interchangeable specifications or as a directly comparable pair of whole-plant net-output ramp guarantees. The study retains the two descriptions as separate modelling cases, with the Section 3.2 mapping explicitly treated as an assumption:

- **R:** uniform 0.5%/min across 50–100%, representing the ARIS / Revision J Section 16.1 summary;
- **BWRX-J:** piecewise 0.5%/min from 50–90% and 2%/min from 90–100%, representing the Section 3.2 description.

The BWRX-J case is an interpretation of published CRD manoeuvring limits mapped onto net electrical output, not a vendor-supplied net-output controller model. The model applies the mapped values symmetrically to upward and downward manoeuvres because the cited public statements do not provide separate directional net-electrical-output response curves. Both the mapping from CRD manoeuvring limits to net electrical output and the symmetric application in both directions are modelling assumptions, not measured plant characteristics.

Revision J also describes reducing electrical output faster by dumping steam to the condenser rather than using the main turbine/generator control valves [6]. This mechanism is not assigned a numerical ramp rate in this study. Steam dumping changes net electrical output without necessarily imposing the same instantaneous change in reactor thermal power; modelling it as a faster reactor-power ramp would conflate distinct physical states. A defensible treatment would require separate reactor thermal-power, steam-flow, turbine and net-electrical-output states, together with condenser configuration data.

### Table 1. Principal sourced parameters and analyst assumptions

| Parameter | Value | Classification |
|---|---:|---|
| Net electrical rating | 300 MWe | Public design reference [6, 7] |
| Rated thermal power | 870 MWth | Public design reference [6] |
| Lower operating boundary | 50% rated output | Public load-following reference [6, 7] |
| 50–90% CRD manoeuvring limit (mapped in model) | 0.5% rated/min | GEH Revision J Section 3.2 [6] |
| 90–100% CRD manoeuvring limit (mapped in model) | 2% rated/min | GEH Revision J Section 3.2 [6] |
| Uniform comparison ramp | 0.5% rated/min | ARIS / GEH Revision J Section 16.1 [6, 7] |
| Hypothetical Cases A/B/C | 50/40/30% floors; 1/2/5%/min | Analyst-defined sensitivity cases |
| Synthetic P1/P2 inputs | 35–100% and 25–100% rated | Deterministic model inputs |
| Part-load penalty coefficients | 0, 0.05, 0.10 | Illustrative analyst assumptions |

## 3. Mathematical model

### 3.1 Scope and state definition

The model represents one already-online generating unit. The state is its net electrical output, \(P_i\), in MWe. At each discrete time index \(i\), a requested output \(r_i\) is supplied. The model applies the operating floor and ceiling and then moves toward the bounded request subject to the current ramp envelope.

The time step is \(\Delta t\) minutes. In the baseline synthetic cases, \(\Delta t=1\) minute and 1,440 samples represent a 24-hour sequence. Every output sample is treated as representative of the interval beginning at its timestamp, so the calculated energy is

E = (Δt / 60) × Σ Pᵢ, for i = 0, …, N−1  [MWh].

The initialisation rule is explicit. When no initial state is supplied, the first output is set equal to the first bounded request (steady-state initialisation). When \(P_0\) is supplied, it is clipped to the permitted range and the first ramp-limited transition occurs one time step later.

### 3.2 Constant-ramp tracking

The bounded request is

qᵢ = min(Pₘₐₓ, max(Pₘᵢₙ, rᵢ)).

For independent upward and downward ramp limits \(R_{\uparrow}\) and \(R_{\downarrow}\), in MW/min, the causal update is

Pᵢ = min(qᵢ, Pᵢ₋₁ + R↑ Δt), when qᵢ ≥ Pᵢ₋₁;

Pᵢ = max(qᵢ, Pᵢ₋₁ − R↓ Δt), when qᵢ < Pᵢ₋₁.

This is a greedy tracking rule. It responds only to the current request and does not anticipate future requests or minimise a whole-horizon objective. It does not model reactor kinetics, reactivity feedback, fuel or xenon evolution, thermal-hydraulic states, turbine dynamics, startup, shutdown, protection logic or operating procedures.

### 3.3 Piecewise power-dependent ramp envelope

For the BWRX-J interpretation, the upward and downward ramp envelopes are represented by contiguous power bands. A step crossing a band boundary consumes the time available in the first band before using the rate in the next band. For example, for an upward step from 270 MWe with a 2-minute interval, the first-band allowance is not applied because the state is already at 90%; the 90–100% band rate is used for the interval. The same integration logic is applied in reverse for downward movement.

The software supports separate upward and downward band definitions. The baseline BWRX-J experiment uses the same published rates in both directions only because direction-specific values were not available in the cited public description. The model checks that the bands are contiguous and cover the full permitted operating range; inputs outside the envelope are rejected rather than silently extrapolated.

### 3.4 Tracking and operating metrics

The study reports:

- daily electrical energy and capacity factor;
- mean absolute error (MAE), root-mean-square error (RMSE) and maximum absolute tracking error;
- target shortfall, the integral of positive \((r_i-P_i)\);
- target overproduction, the integral of positive \((P_i-r_i)\);
- upward- and downward-ramp-limited transitions;
- time-step counts for floor and ceiling clipping; and
- observed maximum upward and downward change rates.

Target shortfall and target overproduction are metrics relative to the requested unit output. They are not equivalent to grid-level unserved energy, renewable curtailment or market surplus because the remainder of the electricity system is outside the model boundary. The ramp-limited percentage uses the number of transitions, \(N-1\), as its denominator.

## 4. Experimental design

### 4.1 Synthetic challenge profiles

Two deterministic 24-hour target curves are retained from the original project:

- **P1, evening peak:** a relatively gentle profile with an overnight trough, daytime shoulders and an evening peak; 35–100% of rated output.
- **P2, duck-curve-like profile:** a deeper midday dip followed by a steep evening rise; 25–100% of rated output.

The profiles are mathematical shapes chosen to exercise operating constraints. They are not measured grid demand, a forecast, a net-load observation or a dispatch instruction.

![Figure 1. Synthetic target profiles P1 and P2; neither is measured grid data.](../results/figures/fig1_synthetic_profiles.png)

### 4.2 Baseline operating cases

Cases A, B and C are retained as hypothetical sensitivities from the original version. Case R is the uniform 0.5%/min public-reference comparator. BWRX-J is the piecewise Section 3.2 interpretation. These cases are not treated as a ranked set of vendor-approved operating modes.

### 4.3 Controlled one-factor comparisons

Two separate experiments are performed on P2:

1. **Minimum-output sweep:** hold the symmetric ramp at 1% of rated power/min and vary the floor across 30%, 40%, 50% and 60%.
2. **Ramp-rate sweep:** hold the floor at 50% and vary the symmetric ramp across 0.25%, 0.5%, 1%, 2%, 3% and 5% of rated power/min.

The sweeps isolate the numerical effect of each parameter within this tracker. The values outside the published BWRX-300 reference are illustrative and should not be interpreted as verified BWRX-300 operating capability.

### 4.4 Initial-condition and parameter-envelope experiments

The BWRX-J P2 case is repeated from initial electrical outputs of 50%, 75% and 100% rated power. A separate 3 × 3 deterministic envelope varies the 50–90% band rate by ±10% and the 90–100% band rate by ±10% around the central Section 3.2 values, while retaining the 50% floor. A directional sensitivity then changes the upward or downward two-band rates independently by factors of 0.5 and 1.5, holding the opposite direction at the reference envelope. These are analyst-selected perturbations for demonstrating directional effects, not BWRX-300 capability values. The selected bounds are not probability distributions, confidence intervals or vendor uncertainty limits.

### 4.5 Part-load conversion sensitivity

The rated-point ratio \(\eta_0=300/870\) is used as a baseline. Since no BWRX-300 part-load efficiency curve was established from the public sources used here, the model includes only an illustrative sensitivity:

η(x) = η₀ [1 − k(1 − x)²], where x = Pₑ / Pₑ,rated.

where \(k=0,0.05,0.10\) is an analyst-selected coefficient. This calculation converts the existing electrical trajectory to an illustrative thermal-input estimate. It does not feed back into the electrical dispatch and is not a BWRX-300 performance prediction.

## 5. Verification and validation strategy

The evidence is separated into four categories.

**Software verification** tests that the implementation follows its stated rules, including bounds, ramp limits, initialisation, piecewise band transitions, input validation and metric calculations.

**Analytical benchmark checks** use independently hand-calculable cases. A 180 MW step at 3 MW/min requires 60 minutes. For the BWRX-J two-band envelope, the 50–90% rise takes 80 minutes and the 90–100% rise takes 5 minutes, for 85 minutes total. The reverse transition takes the same modelled duration because the baseline uses symmetric bands. A uniform 0.5%/min 50–100% change takes 100 minutes. Energy, capacity factor, shortfall and overproduction are checked against small hand-calculated examples.

**Specification consistency checks** compare the model's input values and boundaries with the published GEH and IAEA descriptions. This establishes that the stated public parameters were transcribed into explicit model inputs; it does not establish that the real plant follows the simplified tracker.

**Empirical plant validation** would require time-aligned BWRX-300 operating data or a validated vendor/utility simulator. No such evidence was available for this version. The model is therefore not plant-validated.

The current automated suite contains 77 tests. It includes the analytical and regression checks above, upward and downward closed-form checks for a step crossing both ramp bands, asymmetric up/down behaviour, rejection of incomplete ramp-envelope coverage, and an end-to-end test of the OPSD data adapter and analysis script using a synthetic test fixture. The adapter also verifies all 96 UTC quarter-hour timestamps and records source and derived-file SHA-256 hashes. The OPSD adapter has not been run on the full third-party data package in this study. Even when run with actual grid measurements, that case supplies an external target series; it does not validate reactor dynamics.

## 6. Results

### 6.1 Baseline tracking results

Table 2 reports the two public-reference interpretations for both profiles. The broader historical cases A/B/C are retained in `results/csv/results_table.csv` for reproducibility.

### Table 2. Energy and tracking error for the public-reference cases

| Profile | Case | Daily energy (MWh) | Capacity factor (%) | RMSE (MW) |
|---|---|---:|---:|---:|
| P1 | R | 4,408.40 | 61.23 | 17.06 |
| P1 | BWRX-J | 4,406.84 | 61.21 | 17.00 |
| P2 | R | 4,393.32 | 61.02 | 30.21 |
| P2 | BWRX-J | 4,396.42 | 61.06 | 30.18 |

### Table 3. Directional mismatch and ramp-limited intervals

| Profile | Case | Target shortfall (MWh) | Target overproduction (MWh) | Ramp-limited intervals (%) |
|---|---|---:|---:|---:|
| P1 | R | 19.68 | 185.96 | 5.91 |
| P1 | BWRX-J | 19.38 | 184.11 | 5.56 |
| P2 | R | 73.75 | 314.93 | 6.46 |
| P2 | BWRX-J | 70.65 | 314.93 | 5.49 |

For P1, the maximum requested upward and downward one-minute changes are 3.877 MW/min and 3.216 MW/min, respectively. For P2 they are 8.691 MW/min and 1.469 MW/min. The asymmetry of these profile derivatives shows why a single symmetric ramp requirement can obscure the direction in which the steepest change occurs.

![Figure 2. P2 requested output and simulated trajectories; the lower panel shows request minus output.](../results/figures/fig2_dispatch_comparison.png)

The difference between the two BWRX-300 public-rate interpretations is small for these two synthetic profiles: the P2 RMSE changes from 30.215 MW in R to 30.177 MW in BWRX-J. The faster piecewise band applies only above 90% rated power; the P2 mismatch is also strongly influenced by the 50% floor and the shortfall/overproduction trade-off. This is a property of the selected synthetic target and the simplified tracker, not a conclusion about the real reactor.

![Figure 3. Public BWRX-300 power-manoeuvring rate descriptions used as separate model cases.](../results/figures/fig3_bwrx_ramp_envelope.png)

### 6.2 Controlled minimum-output and ramp-rate comparisons

Table 4 shows the P2 controlled comparisons. When the ramp is fixed at 1%/min, raising the minimum output progressively increases RMSE and target overproduction. This directly illustrates the effect of a floor when the requested target spends time below that floor.

At a fixed 50% minimum, increasing the ramp rate reduces tracking error, particularly between 0.25% and 2%/min. RMSE changes only slightly between 3% and 5%/min; in this synthetic case the ramp constraint is no longer binding at 3%/min, and further ramp increase does not improve the result. The remaining tracking error is mainly associated with the minimum-output floor.

### Table 4. P2 one-factor sensitivity results

| Experiment | Fixed parameter | Varied parameter | RMSE (MW) | Target shortfall (MWh) | Target overproduction (MWh) |
|---|---|---|---:|---:|---:|
| Minimum-output sweep | Ramp = 1%/min | Floor = 30% | 7.29 | 22.68 | 23.21 |
| Minimum-output sweep | Ramp = 1%/min | Floor = 40% | 15.13 | 22.68 | 128.35 |
| Minimum-output sweep | Ramp = 1%/min | Floor = 50% | 27.45 | 22.68 | 314.93 |
| Minimum-output sweep | Ramp = 1%/min | Floor = 60% | 44.70 | 18.93 | 715.69 |
| Ramp-rate sweep | Floor = 50% | Ramp = 0.25%/min | 36.83 | 189.33 | 345.36 |
| Ramp-rate sweep | Floor = 50% | Ramp = 0.50%/min | 30.21 | 73.75 | 314.93 |
| Ramp-rate sweep | Floor = 50% | Ramp = 1.00%/min | 27.45 | 22.68 | 314.93 |
| Ramp-rate sweep | Floor = 50% | Ramp = 2.00%/min | 26.71 | 2.73 | 314.93 |
| Ramp-rate sweep | Floor = 50% | Ramp = 3.00%/min | 26.68 | 0.00 | 314.93 |
| Ramp-rate sweep | Floor = 50% | Ramp = 5.00%/min | 26.68 | 0.00 | 314.93 |

![Figure 4. Controlled P2 comparisons separate the minimum-output floor from symmetric ramp-rate effects.](../results/figures/fig4_controlled_factorial.png)

### 6.3 Initial-condition sensitivity

The P2 BWRX-J RMSE is 30.18 MW when the initial output is 50%, 30.82 MW from 75%, and 34.18 MW from 100%. The higher starting output increases overproduction against the early target values. These results show that initial state affects the first transitions and daily error metrics. They do not represent startup, shutdown or a feasible pre-day operating schedule.

### Table 5. P2 BWRX-J sensitivity to initial output

| Initial output | RMSE (MW) | Target shortfall (MWh) | Target overproduction (MWh) |
|---:|---:|---:|---:|
| 50% (150 MWe) | 30.18 | 71.74 | 314.93 |
| 75% (225 MWe) | 30.82 | 70.65 | 337.55 |
| 100% (300 MWe) | 34.18 | 70.65 | 393.67 |

![Figure 5. Initial operating output changes the P2 tracking error and energy mismatch.](../results/figures/fig5_initial_condition.png)

### 6.4 Two-band parameter envelope

With the 50% floor fixed, varying the 50–90% and 90–100% ramp-band rates independently across the 3 × 3 analyst-selected range produces P2 RMSE values from 29.63 to 30.87 MW, with a median of 30.18 MW. The corresponding target-shortfall range is 61.24–82.48 MWh. Target overproduction is unchanged at 314.93 MWh across these nine cases. This indicates that, for the selected P2 profile and the chosen rate perturbations, changes in ramp limits primarily influence how much of the requested upward trajectory is initially missed; they do not remove the output floor's overproduction effect.

![Figure 6. P2 RMSE sensitivity to the low- and high-power ramp-band values, with the minimum output fixed at 50%.](../results/figures/fig6_parameter_envelope.png)

Within the tested ranges, the variation in RMSE comes from the 50–90% band rate; changing the 90–100% band rate has no visible effect at the reported precision.

### Table 6. Summary of the nine deterministic parameter-envelope scenarios

| Metric | Minimum | Median | Maximum |
|---|---:|---:|---:|
| RMSE (MW) | 29.63 | 30.18 | 30.87 |
| Target shortfall (MWh) | 61.24 | 70.65 | 82.48 |
| Target overproduction (MWh) | 314.93 | 314.93 | 314.93 |
| Electrical energy (MWh) | 4,384.59 | 4,396.42 | 4,405.83 |

The envelope is deterministic. It is not a probabilistic uncertainty analysis and does not imply confidence bounds on BWRX-300 performance.

### 6.5 Asymmetric upward/downward ramp sensitivity

The model permits separate upward and downward ramp envelopes. To show why this matters, the P2 profile is repeated with one direction's two-band rates reduced or increased by 50% while the opposite direction remains at the detailed reference rates. The rates in this experiment are analyst-selected perturbations and are not claimed to be measured directional BWRX-300 limits.

### Table 7. P2 directional ramp sensitivity using analyst-selected rate perturbations

| Scenario | Upward 50–90% / 90–100% (% rated/min) | Downward 50–90% / 90–100% (% rated/min) | RMSE (MW) | Shortfall (MWh) | Overproduction (MWh) | Up-limited steps | Down-limited steps |
|---|---:|---:|---:|---:|---:|---:|---:|
| Symmetric reference | 0.50 / 2.00 | 0.50 / 2.00 | 30.18 | 70.65 | 314.93 | 79 | 0 |
| Upward rates ×0.5 | 0.25 / 1.00 | 0.50 / 2.00 | 36.48 | 181.94 | 314.93 | 165 | 0 |
| Downward rates ×0.5 | 0.50 / 2.00 | 0.25 / 1.00 | 30.20 | 70.65 | 321.28 | 79 | 82 |
| Upward rates ×1.5 | 0.75 / 3.00 | 0.50 / 2.00 | 28.25 | 36.98 | 314.93 | 51 | 0 |
| Downward rates ×1.5 | 0.50 / 2.00 | 0.75 / 3.00 | 30.18 | 70.65 | 314.93 | 79 | 0 |

![Figure 7. Directional sensitivity shows how slower upward movement increases target shortfall, while slower downward movement increases overproduction.](../results/figures/fig7_directional_ramp_sensitivity.png)

The steep evening rise in P2 makes upward flexibility more influential in this selected profile. Halving the upward rates raises RMSE from 30.18 to 36.48 MW and target shortfall from 70.65 to 181.94 MWh. Halving downward rates instead creates 82 downward-limited transitions and increases overproduction from 314.93 to 321.28 MWh, with a smaller RMSE change. This directional result is profile-dependent; it does not establish real-plant asymmetry.

### 6.6 Illustrative part-load thermal-input sensitivity

Table 8 shows the effect of the assumed part-load penalty function on the estimated thermal input for the P2 BWRX-J electrical trajectory. With the penalty coefficient increasing from 0 to 0.10, the assumed efficiency at 50% falls from 34.48% to 33.62%, and daily thermal energy rises from 12,749.63 to 12,951.48 MWhth. The electrical trajectory remains fixed. These figures demonstrate sensitivity to an illustrative curve only; they are not derived from BWRX-300 performance maps.

### Table 8. Illustrative part-load conversion sensitivity

| Assumed penalty coefficient, k | Assumed efficiency at 50% (%) | At 75% (%) | At 100% (%) | Thermal energy (MWhth) |
|---:|---:|---:|---:|---:|
| 0.00 | 34.48 | 34.48 | 34.48 | 12,749.63 |
| 0.05 | 34.05 | 34.38 | 34.48 | 12,849.43 |
| 0.10 | 33.62 | 34.27 | 34.48 | 12,951.48 |

## 7. Discussion

The controlled experiments demonstrate that the minimum-output floor and the ramp limit affect tracking in different ways. A higher floor produces overproduction whenever the requested trajectory is below the floor. A finite ramp rate produces transient lag when the bounded request changes more quickly than the unit can move. Varying both at the same time, as in the original A/B/C case set, does not isolate either effect; the one-factor sweeps therefore vary one parameter at a time.

The P2 ramp-rate sweep also demonstrates a saturation point. RMSE decreases as the allowed ramp increases, but the improvement is negligible once the model can follow the upward changes in the bounded request. In this profile, the 3% and 5%/min results are equal to the reported precision. The remaining error reflects the floor and the shape of the target, rather than a need for still faster ramping.

The piecewise BWRX-J case and the uniform 0.5%/min comparator yield similar results in the two challenge profiles. Under the study's reduced-order mapping, the piecewise envelope gives a faster response only above 90% rated power, so its benefit is limited to intervals where the requested trajectory traverses that band. This modest difference should not be overinterpreted: the CRD manoeuvring limits are not a direct specification of whole-plant net electrical-output ramp capability, Section 16.1 provides a separate daily load-following summary, the profiles are synthetic, and the model is not a detailed plant controller.

The initial-condition experiment confirms that the same target series can produce different daily results depending on the starting output. Therefore, future tests using measured grid signals should specify the initial state explicitly or justify steady-state initialisation. Similarly, an external system-demand profile cannot be assigned directly to a single reactor unit without a transparent allocation or dispatch rule. The OPSD adapter makes such an allocation explicit, but its gross residual-load proxy omits interconnection flows, other generation, storage, curtailment, reserves and network constraints.

Finally, the rated-point ratio is not a substitute for a part-load efficiency map. The illustrative curve is retained as a sensitivity tool but should not be used to infer thermal performance, fuel use or economics for the BWRX-300. Steam dumping should also remain outside the current tracker until reactor thermal power and net electrical output are represented separately.

## 8. Limitations

The current model and results have the following limitations:

1. **Synthetic operating requests:** P1 and P2 are mathematical stress profiles, not measured demand or dispatch signals.
2. **Reduced-order response:** the model is a causal ramp-and-floor tracker, not a reactor kinetics, thermal-hydraulic, turbine or integrated balance-of-plant model.
3. **No plant operating data:** no BWRX-300 transient measurement or vendor-approved validated simulation was available; predictive plant validity is not established.
4. **Public-parameter interpretation:** two published BWRX-300 descriptions are represented separately because their stated ramp information differs in detail. The 0.5%/min and 2%/min bands are not independently calibrated against plant data.
5. **Directional symmetry in the reference case:** the baseline applies equal upward and downward rates; the software supports independent rates, but public direction-specific values were not available in the sources used.
6. **No steam-dump model:** steam dumping is described qualitatively but is not converted to a numerical electrical ramp limit.
7. **No fuel-cycle or core effects:** xenon, fuel depletion, thermal margins, local power distribution, fuel-performance effects, control-rod pattern constraints and cycle-dependent manoeuvring limits are omitted.
8. **No startup or shutdown:** the unit is assumed online and within its operating window throughout the sequence.
9. **Simplified part-load conversion:** the assumed efficiency penalty is illustrative and does not feed back to the dispatch calculation.
10. **Single unit and short horizon:** baseline scenarios cover one unit and one day. The solver can process longer series, but no multi-day plant study is reported.
11. **No grid optimisation:** no other generators, storage, reserves, transmission, market prices or grid frequency are modelled.
12. **External dataset not executed in this study:** the OPSD adapter is implemented and tested using fixtures, but no real OPSD CSV case is included in the numerical results.

## 9. Conclusions

A transparent causal model has been implemented for a 300 MWe BWRX-300-referenced unit. The study separates minimum-output and ramp-rate effects through controlled one-factor experiments, supports asymmetric and piecewise ramp envelopes, tests sensitivity to initial output, provides deterministic parameter-envelope and directional-ramp sensitivities, and records target shortfall and overproduction independently. The software passes 77 automated tests and reproduces analytical constant-ramp and piecewise-band travel-time benchmarks.

Within the synthetic P2 case, raising the minimum output from 30% to 60% at a fixed 1%/min ramp increases RMSE from 7.29 to 44.70 MW, while increasing the ramp from 0.25%/min to 3%/min at a fixed 50% minimum reduces RMSE from 36.83 to 26.68 MW. The latter response then plateaus. The two public BWRX-300 rate interpretations produce similar results on the two selected profiles, the initial operating condition measurably affects daily metrics, and the asymmetric perturbations show that the steeper upward P2 transition is more sensitive to upward-rate assumptions than to downward-rate assumptions.

These findings demonstrate the behaviour of the mathematical tracker under the stated synthetic requests and assumptions. They do not establish real BWRX-300 operating performance, safety, economic value or grid-service capability. Before this work is submitted as an original peer-reviewed research article, it requires a human-led literature review and technical review, a real electricity-system case using a declared dispatch-allocation method, and—if plant-predictive claims are intended—comparison with measured plant data or an independently validated plant simulator. The present release is best described as a reproducible engineering case study and manuscript draft, not a plant-validated publication.

## 10. Reproducibility and data availability

The complete source code, configuration, tests, input profiles, generated CSV results, and figures are supplied in this repository. The self-contained results are regenerated with:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python run_study.py
```

The external OPSD adapter is optional. OPSD's 2020-10-06 time-series package contains load, wind and solar data for 32 European countries from 2015 to mid-2020 and provides separate 15-minute files [8]. Its 15-minute single-index CSV is approximately 107 MB; it is not bundled here. The script expects a complete UTC day with every 15-minute timestamp from 00:00 through 23:45, records the selected allocation fraction, and writes source/derived-file SHA-256 provenance metadata. No OPSD-derived result is claimed in this manuscript.

## References

[1] Chang, C.-k., and H. C. Oyando. “Review of the Requirements for Load Following of Small Modular Reactors.” *Energies* 15, no. 17 (2022): 6327. https://doi.org/10.3390/en15176327.

[2] Žerovnik, G., D. Čalič, S. Gerkšič, M. Kromar, J. Malec, A. Mihelčič, A. Trkov, and L. Snoj. “An Overview of Power Reactor Kinetics and Control in Load-Following Operation Modes.” *Frontiers in Energy Research* 11 (2023): 1111357. https://doi.org/10.3389/fenrg.2023.1111357.

[3] Zhang, Z., and J. Jiang. “On Load-Following Operations of Small Modular Reactors.” *Progress in Nuclear Energy* 173 (2024): 105274. https://doi.org/10.1016/j.pnucene.2024.105274.

[4] Masotti, G. C., S. Lorenzi, and M. E. Ricotti. “Dynamic Modelling and Control of a Small Modular Reactor in Load Following by Cogeneration Mode.” *Nuclear Engineering and Design* 445 (2025): 114518. https://doi.org/10.1016/j.nucengdes.2025.114518.

[5] Wang, J., Z. You, J. Tan, Y. Wu, and R. Jing. “Small Modular Reactors in Integrated Energy Systems: Load-Following Performance under Power Demand Optimization.” *Annals of Nuclear Energy* 225 (2026): 111748. https://doi.org/10.1016/j.anucene.2025.111748.

[6] GE Hitachi Nuclear Energy Americas LLC. *BWRX-300 General Description*, document 005N9751, Revision J, June 2026. Sections 3.2 and 16.1. https://www.gevernova.com/content/dam/gevernova-nuclear/global/en_us/documents/carbon-free-power/005N9751-BWRX-300-General-Description.pdf.

[7] International Atomic Energy Agency. *ARIS: BWRX-300 Status Report*. Published 11 October 2024. BWRX-300 data sheet, load-following entry. https://aris.iaea.org/api/DSR/Download?DSRRequestId=60.

[8] Open Power System Data. *Time Series: Load, Wind and Solar, Prices in Hourly/15-Minute Resolution*, package version 2020-10-06. https://doi.org/10.25832/time_series/2020-10-06.

## AI assistance disclosure

Generative AI (ChatGPT, OpenAI) was used extensively in the initial implementation and in the subsequent code, testing, visualisation and manuscript-development work. The human author is responsible for independently reviewing and reproducing the work, checking the accuracy of all sources and technical interpretations, approving the final conclusions, and complying with the target institution's and publisher's policies on AI-assisted work. This statement is a disclosure of assistance and does not identify an AI system as an author.
