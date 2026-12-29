# Reference parameters and evidence classification

| Parameter | Value used | Evidence class | Source / interpretation |
|---|---:|---|---|
| Net electrical rating | 300 MWe | Public design value | GEH BWRX-300 General Description Rev J; IAEA ARIS |
| Reactor thermal rating | 870 MWth | Public design value | GEH BWRX-300 General Description Rev J, rated core thermal-power data; nameplate context only |
| Rated-point electric/thermal ratio | 34.48% | Derived | 300/870; not a part-load curve |
| Minimum normal load in model | 50% | Public load-following lower boundary | IAEA ARIS and GEH Rev J; Sections 3.2 and 16.1 |
| 50-90% rod-drive manoeuvring rate | 0.5% rated/min | Published design parameter | GEH Rev J, Section 3.2 (page 39); fine-motion control-rod drive (FMCRD) power manoeuvres |
| 90-100% rod-drive manoeuvring rate | 2% rated/min | Published design parameter | GEH Rev J, Section 3.2 (page 39); FMCRD power changes |
| Uniform 50-100% comparator | 0.5% rated/min | Published summary value | IAEA ARIS BWRX-300 data sheet and GEH Rev J, Section 16.1 (page 98) |
| Faster electrical reduction via steam dumping | Qualitative only | Public design description | GEH Rev J, Section 16.1; requires turbine/condenser modelling and is not assigned a numerical rate |
| Cases A/B/C | As listed in config.py | Analyst assumptions | Kept solely as hypothetical sensitivity cases |
| Parameter-envelope bounds | As listed in config.py | Analyst assumptions | Deterministic robustness scenarios, not probability bounds |
| Part-load efficiency penalty | k=0, 0.05, 0.10 | Analyst assumptions | Illustrative only; not BWRX-300 performance data |
| P1/P2 profiles | Synthetic | Model inputs | Deterministic mathematical shapes, not observations |

## Important distinction between public rate descriptions

GEH Revision J Section 3.2 (page 39) gives fine-motion control-rod-drive (CRD) power manoeuvring limits: 0.5%/minute from 50-90% and 2%/minute from 90-100%. These CRD limits do not directly specify the net electrical-output ramp capability of the complete plant. The project maps them onto a net-electrical-output envelope only as a reduced-order modelling assumption; this mapping is not validated plant performance. Section 16.1 (page 98) separately describes daily 50-100% load following at 0.5%/minute. The IAEA ARIS data sheet also lists 50-100% at 0.5%/minute. Sections 3.2 and 16.1 have different contexts and levels of detail, so the project retains them as separate modelling cases rather than treating them as interchangeable whole-plant ramp specifications:

- `R`: uniform 0.5%/minute over 50-100% (conservative/public summary comparator);
- `BWRX-J`: piecewise 0.5%/minute over 50-90% and 2%/minute over 90-100% (detailed Section 3.2 interpretation).

The mapped BWRX-J envelope is applied symmetrically to upward and downward changes because the cited public descriptions do not provide separate directional net-electrical-output response curves. This symmetry is also an analyst modelling assumption. The project does not infer a numerical steam-dump ramp rate from a qualitative statement. It does not claim that a CRD manoeuvring limit mapped to net electrical output is an observed operating response or an independently validated trajectory.

## Sources

1. GE Hitachi Nuclear Energy Americas LLC. *BWRX-300 General Description*, 005N9751, Revision J, June 2026. Sections 3.2 (page 39) and 16.1 (page 98). https://www.gevernova.com/content/dam/gevernova-nuclear/global/en_us/documents/carbon-free-power/005N9751-BWRX-300-General-Description.pdf
2. International Atomic Energy Agency. *ARIS: BWRX-300 Status Report*, published 11 October 2024; downloaded 2 November 2026. Load-following entry: 50-100%, 0.5% per minute. https://aris.iaea.org/api/DSR/Download?DSRRequestId=60
3. GE Vernova. BWRX-300 public technology information. https://www.gevernova.com/nuclear/uk-smr/smr-technology
4. Open Power System Data. *Time series: load, wind and solar, prices in hourly/15-minute resolution*, 2020-10-06 release. https://doi.org/10.25832/time_series/2020-10-06
5. Chang, C.-k., and H. C. Oyando. “Review of the Requirements for Load Following of Small Modular Reactors.” *Energies* 15, no. 17 (2022): 6327. https://doi.org/10.3390/en15176327.
6. Žerovnik, G., D. Čalič, S. Gerkšič, M. Kromar, J. Malec, A. Mihelčič, A. Trkov, and L. Snoj. “An Overview of Power Reactor Kinetics and Control in Load-Following Operation Modes.” *Frontiers in Energy Research* 11 (2023): 1111357. https://doi.org/10.3389/fenrg.2023.1111357.
7. Zhang, Z., and J. Jiang. “On Load-Following Operations of Small Modular Reactors.” *Progress in Nuclear Energy* 173 (2024): 105274. https://doi.org/10.1016/j.pnucene.2024.105274.
8. Masotti, G. C., S. Lorenzi, and M. E. Ricotti. “Dynamic Modelling and Control of a Small Modular Reactor in Load Following by Cogeneration Mode.” *Nuclear Engineering and Design* 445 (2025): 114518. https://doi.org/10.1016/j.nucengdes.2025.114518.
9. Wang, J., Z. You, J. Tan, Y. Wu, and R. Jing. “Small Modular Reactors in Integrated Energy Systems: Load-Following Performance under Power Demand Optimization.” *Annals of Nuclear Energy* 225 (2026): 111748. https://doi.org/10.1016/j.anucene.2025.111748.
