# Model methodology

## 1. Scope

The model represents one SMR-referenced generating unit at the electrical system boundary. BWRX-300 is used as the reference technology for nominal ratings. The code does not simulate reactor-core physics, boiling-water reactor thermal-hydraulics, turbine-cycle dynamics, plant control logic, safety systems or grid network constraints.

## 2. Reference values and conversion approximation

The model uses a net electrical reference rating of 300 MWe and a reactor thermal reference rating of 870 MWth. The derived ratio is

\[
\eta_0 = \frac{P_{e,\mathrm{rated}}}{P_{th,\mathrm{rated}}}
       = \frac{300}{870} \approx 0.3448.
\]

Electrical output is converted to an equivalent thermal-power quantity using

\[
P_{th}(t)=\frac{P_e(t)}{\eta_0}.
\]

This is a constant-ratio scaling approximation. It is not a thermodynamic efficiency map, a heat-balance calculation or a part-load turbine model.

## 3. Synthetic target signal

A deterministic, model-generated 24-hour signal is created at one-minute resolution. Its normalized values range from 0.35 to 1.00 of the 300 MWe reference rating. Gaussian-shaped components create an overnight trough, daytime shoulders and a sharp evening peak. The signal is a requested electrical output trajectory, not observed electricity demand, a forecast or a measured net-load series.

The time grid contains 1,440 samples. Under the model's sample-duration convention, each sample represents one full minute, so the represented duration is 24 hours.

## 4. Dispatch algorithm

For a target \(P_{target}(t)\), the bounded target is

\[
P_b(t)=\min\{P_{max},\max[P_{min},P_{target}(t)]\}.
\]

For each subsequent sample, the previous output is adjusted subject to asymmetric ramp limits:

\[
P(t)=\min\{P_b(t),P(t-1)+R_{up}\Delta t\},
\]

with the lower ramp bound \(P(t-1)-R_{down}\Delta t\) also enforced. The resulting value is kept within \([P_{min},P_{max}]\).

The steady-start convention is explicit: if `p0=None`, the first sample is initialized directly at the first bounded target and no pre-simulation ramp is represented. If `p0` is supplied, it is the output assigned at the first simulated sample; ramp constraints apply between later samples. This is a simplified discrete-time dispatch rule, not a representation of a plant controller.

## 5. Scenarios

- **S1:** constant full-output baseload at 300 MWe.
- **S3:** load-following using Case B.
- **S4:** Cases A, B and C, each with a different illustrative minimum-output and ramp-rate pair.
- **Sensitivity grid:** three minimum-output fractions (50%, 40%, 30%) crossed with four ramp rates (0.5%, 1%, 2%, 5% of rated output per minute).

All A–C operating limits are analyst-selected sensitivity assumptions, not confirmed plant limits. The 0.5%/min sensitivity-grid value is included as a test point and is not a fourth case or a plant-validation claim.

## 6. Performance indicators

For sample duration \(\Delta t\) in minutes:

\[
E=\sum_i P_i\frac{\Delta t}{60},\qquad
CF=\frac{E}{P_{rated}(N\Delta t/60)}\times100\%.
\]

Tracking error is \(e_i=P_{target,i}-P_i\). MAE and RMSE are calculated from this error series. Target-shortfall energy integrates positive error; target-overproduction energy integrates negative error magnitude. These are deviations from the requested target and must not be described as measured grid unmet demand or actual market surplus.

`Ramping_steps` counts all non-zero output-change intervals; it does not count only intervals in which a ramp constraint is binding. Maximum upward and downward ramp rates are reported separately.

## 7. Reproducibility

Run `python run_all.py` from the project root or by absolute path. The script creates output directories, regenerates the synthetic profile, result CSVs, seven figures and `results/csv/run_metadata.json`. Run `python -m pytest -q` to execute the automated tests.
