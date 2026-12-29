# Research design and contribution

## Working title

**Minimum-output and power-ramp constraints in an SMR-referenced load-following unit: a transparent BWRX-300 parameter study**

## Research problem

A minimum stable output and a maximum allowable power-change rate constrain the trajectories an online generating unit can deliver. Treating these two effects together can make it difficult to attribute tracking error to either one. In addition, public descriptions may present manoeuvring limits at different levels of detail. This project provides a reproducible way to separate these effects for a single BWRX-300-referenced 300 MWe unit without presenting the tracker as a plant controller.

## Questions and hypotheses

- **RQ1 — Minimum output:** at a fixed ramp rate, increasing the minimum output should increase overproduction whenever the requested trajectory spends time below that floor.
- **RQ2 — Ramp rate:** at a fixed minimum output, increasing ramp capability should reduce tracking lag until the ramp envelope is no longer active; beyond that threshold, remaining error is primarily attributable to output clipping.
- **RQ3 — Published manoeuvring envelope:** a piecewise envelope formed by mapping the published control-rod-drive manoeuvring limits onto net electrical output as a reduced-order assumption should differ from a uniform 0.5%/minute comparator, particularly in transitions through 90-100% power.
- **RQ4 — Initial state and uncertainty:** tracking indicators should depend on the initial power and on the selected operating-envelope parameters.

These hypotheses are tested on two synthetic stress profiles. Their confirmation on synthetic cases establishes internal behaviour, not a universal operational conclusion.

## Positioning against prior work

Published work has already reviewed SMR load-following requirements and operating modes [1, 3], surveyed reactor kinetics and control methods and proposed reference scenarios for model intercomparison [2], and developed higher-fidelity dynamic or integrated-energy-system models [4, 5]. This repository therefore does not claim that SMR load-following modelling, ramp constraints or a power-tracking algorithm are new. Its narrower contribution is an inspectable engineering case study that isolates the contribution of a minimum-output floor from ramp constraints under explicitly stated, BWRX-300-referenced parameter interpretations. It is intended as a reproducible learning and screening model, not as an alternative to detailed reactor/system simulators.

## Reproducible contribution

The contribution is an application-focused, openly inspectable modelling and experiment package comprising:

1. a causal tracker with independent upward and downward ramp limits;
2. a piecewise power-dependent ramp integrator;
3. explicit parallel treatment of the more detailed BWRX-300 Revision J Section 3.2 control-rod-drive manoeuvring limits (mapped to net electrical output as an explicit reduced-order assumption) and the separate uniform 0.5%/minute public summary value;
4. controlled one-factor experiments that remove the original confounding between minimum-output and ramp-rate changes;
5. initial-condition, deterministic parameter-envelope and asymmetric up/down-rate sensitivity;
6. transparent output shortfall and overproduction metrics;
7. an optional native-resolution OPSD residual-load allocation workflow;
8. analytical benchmarks, automated regression tests and a clear non-validation statement.

The project does not present the controlled tracker as a novel numerical algorithm. The primary value is transparency: independent one-factor experiments, exact ramp-envelope interpretation, openly available source parameters, testable numerical invariants and an explicit distinction between specification consistency and plant validation.

## Experimental design

The baseline has two deterministic, 24-hour synthetic profiles at one-minute resolution. For the controlled minimum-output experiment, ramp is fixed at 1% of rated power/minute and minimum output is varied from 30% to 60%. For the controlled ramp experiment, minimum output is fixed at 50% and ramp is varied from 0.25% to 5% of rated power/minute. The BWRX-J case separately applies the two-band Section 3.2 rates. Initial output is varied at 50%, 75% and 100%. An analyst-selected parameter envelope keeps the published 50% minimum output fixed and varies the 50-90% and 90-100% ramp-band rates independently. A separate directional experiment scales one direction's piecewise ramp bands by 0.5 or 1.5 while keeping the other direction at the reference envelope; these are perturbations, not inferred plant asymmetry.

## Interpretation boundary

The synthetic profile results show how this model responds to shaped trajectories. The optional OPSD workflow is implemented and tested end-to-end against a synthetic fixture, but the underlying 107 MB OPSD file was not downloaded for the reported study and no real-grid results are claimed. If run with OPSD, the conversion from German gross residual-load proxy to a 300 MWe unit target still requires an explicit allocation fraction. Neither the use of real grid data nor agreement with a ramp-rate datasheet validates reactor dynamics. Plant-level predictive validation would require plant measurements or an independently validated plant simulator.

## References

[1] Chang and Oyando (2022), *Energies*, 15(17), 6327. https://doi.org/10.3390/en15176327.

[2] Žerovnik et al. (2023), *Frontiers in Energy Research*, 11, 1111357. https://doi.org/10.3389/fenrg.2023.1111357.

[3] Zhang and Jiang (2024), *Progress in Nuclear Energy*, 173, 105274. https://doi.org/10.1016/j.pnucene.2024.105274.

[4] Masotti, Lorenzi and Ricotti (2025), *Nuclear Engineering and Design*, 445, 114518. https://doi.org/10.1016/j.nucengdes.2025.114518.

[5] Wang et al. (2026), *Annals of Nuclear Energy*, 225, 111748. https://doi.org/10.1016/j.anucene.2025.111748.
