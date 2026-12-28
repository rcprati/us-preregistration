# US Pre-registration v1, Addendum 3: evaluation script, rules left open by v1, and an erratum

_DRAFT of 2026-12-28; it counts only once deposited (commit with a server-side timestamp) **before the 2026 results are entered in the evaluation script**. Unlike v1 and Addenda 1 and 2, it is written **after election day** (2026-11-03); Section 1 states what that implies. It is a **new file**: it does not replace or alter `preregistration_us_v1.md` (SHA-256 `7b95a1b6c54cace839c2…`, tag `preregistration-us-v1`), Addendum 1 (SHA-256 `5848239111f6…`, tag `preregistration-us-v1-addendum-1`), Addendum 2 (SHA-256 `2198905fd4ea…`, tag `preregistration-us-v1-addendum-2`), the frozen scripts or the frozen reference outputs. Hypotheses H1–H7, the null parameters, the expected values of Addendum 2, the fundamentals reference and the interpretation rules are **unchanged**._

## 1. Knowledge state at the time of this addendum

**This addendum is not outcome-blind in the sense of v1.** The election has taken place and its results are public. What was fixed before the election is in v1 and Addenda 1 and 2: the hypotheses, the forecasts, the expected values and simulated intervals, the reference and the reading rules. What this addendum adds is the code that applies them and the choices of Section 3, which v1 left open. A reader who prefers to disregard those choices can recompute H1–H3 from v1 and Addendum 2 alone.

**What the author had seen of the 2026 US results when this addendum was deposited:**

- National outcome (House and Senate control, seat totals): seen, the overall result only.
- Results of individual House or Senate contests: not seen.
- National House vote, or published assessments of the 2026 polls or forecasts (including Split Ticket's own): not seen.
- Any α, β, Brier score or other statistic of H1–H7 computed on 2026 results: none.

The overall result is informative about the number of seats won by the D side, and so about the direction of δ̂ (H5) and, in part, of α−β (H2). It says nothing direct about H1 or H3, which depend on the individual contests. The rules of Section 3 were set without using it.

**How the script was written.** The script and the draft of this text were prepared on 2026-12-28 with an AI assistant (Claude, Anthropic). In that work no 2026 US result was looked up, opened or used; the script was run only on simulated or invented outcomes.

## 2. The evaluation script

`code/us_evaluate_2026.py` (standard library only), SHA-256 `842c95abc3949fd5f56a442fea8f1e61a2e022a89e16fe85bc5003c312bc40ac`. It is a new file and not one of the scripts frozen in v1.

- **Inputs.** The final capture (Addendum 2) and the frozen reference, both checked against their registered SHA-256; one results file per chamber, with the outcome, certification status, runoff flag, source and retrieval date of each contest. The script stops if a hash differs, if a contest is missing or repeated, or if a result has no source.
- **Same null as Addendum 2.** It repeats the random draws of the frozen script (seed 57, B = 5000, same order) and stops unless all the 5%, 50% and 95% values of Addendum 2, Section 3, are reproduced at the precision printed there. They are.
- **Output.** H1–H3 for the House, H4 for the Senate, H5, the sensitivities of v1 (Section 4) and, if the data are obtained, H6 and H7, each with the observed value and its position in the correlated and independent nulls.
- **Checks made.** The statistics, the H3 interval and δ̂ agree with an independent implementation (numpy, scipy). The cycle ICCs of earlier cycles reproduce the paper's (House 0.86, Senate 0.82 for α−β). In 3000 further draws from the correlated null, the H2 interval covers 89.8% of the outcomes in the House.

**Strength of H1.** In the same 3000 draws, BS_obs / BS_cal is below 1 in 54% of the cases for the House, although the forecast is calibrated by construction. v1 (Section 5) already gave this probability as about 50%. A ratio below 1 is therefore weak evidence of under-confidence by itself, and H1 will be reported together with its position in the null.

## 3. Rules that v1 leaves open

**Coding of the outcome.** The rule of v1 stands: y = 1 if the candidate on the D side of the file (`dem_name`) wins the seat, with independents listed there counted on that side. For cases it does not name:

1. *Eventual Nominee.* v1 covers the Louisiana Senate race. The final capture also has "Eventual Nominee" in five House districts: LA-03 and LA-04 (D side), LA-02 (R side), LA-05 and LA-06 (both sides). The same rule applies: the side is that party's nominee, whoever runs.
2. *Replaced candidates.* A candidate replaced after the capture passes the side to the replacement.
3. *Two candidates of one party.* The contest takes the side given by the file (D in CA-04, CA-07, CA-11, CA-14, CA-29, CA-34 and CA-37; R in CA-40).
4. *Winner on neither side of the file.* y = 0, because the D side did not win.
5. *Runoffs.* The winner of the runoff counts. As in v1, results are reported with and without the contests that went to a runoff, and with and without those not yet certified.

**Statistics.**

6. *Position in the null:* mid-percentile, P(simulated < observed) + P(simulated = observed) / 2.
7. *Inside the interval (H2):* between the simulated 5% and 95% quantiles, inclusive. For the full House this is the interval of Addendum 2, [−0.0474; +0.0367].
8. *Sensitivities:* the same simulated outcomes, restricted to the subset; BS_cal is recomputed on the subset. H1–H3 are judged on all 435 districts, and the subsets are reported as sensitivities.
9. *Single-candidate districts:* the 17 districts with "Not Contested" on either side of the final capture, namely the eight of rule 3 and CA-12, FL-10, MA-01, MA-02, MA-05, MA-07, NJ-08, PA-03 and WI-02. The list comes from the pre-election file and not from the results.
10. *H3 bootstrap:* states drawn with replacement, each with all its districts; the difference is the sum over the districts drawn divided by their number; percentile interval. Seed and B as in v1 (58, 5000).
11. *δ̂ (H5):* p is clipped to [0.0005, 0.9995], as in the frozen `us_national_shock.py`. No other statistic clips p.
12. *Generic-ballot error (H5):* +6.98 minus the observed national two-party House margin, 100·(D − R)/(D + R). A positive value means that the polls overstated the Democrats, whereas δ̂ > 0 means that the D side did better than forecast, so *opposite* signs point to the same side of the error.
13. *Oracle reference (exploratory):* the frozen reference shifted on the probit scale from its environment (+6.98) to the observed national margin, with its own frozen margin coefficient (1.826 per 10 points).
14. *H6 and H7 (exploratory, conditional):* the ICC is a one-way random-effects ANOVA over the cycles from 2018 (House) or 2016 (Senate) to 2026; the Spearman correlation uses the forecasters present in 2024 and 2026. A forecaster enters only if it covers every contest with a result. The minimum numbers of forecasters are those of v1 (3 and 5).

## 4. Erratum to Addenda 1 and 2

The header of Addenda 1 and 2 identifies `preregistration_us_v1.md` by the SHA-256 `ce202bc0621efb321816…`. That is the hash of the author's unpublished Portuguese draft, copied by mistake. The correct value is

`7b95a1b6c54cace839c2c804acb645abeec3472dfbfebe6bc511dbb5a14cca2e`,

as recorded in `preregistration_us_v1.sha256` since the first commit. The file `preregistration_us_v1.md` is identical under the tags `preregistration-us-v1`, `preregistration-us-v1-addendum-1` and `preregistration-us-v1-addendum-2`; the error is only in the text of the addenda, which are not edited.

## 5. Integrity and deposit

- Intended deposit: `preregistration_us_v1_addendum_3.md`, `preregistration_us_v1_addendum_3.sha256` and `code/us_evaluate_2026.py` in this repository, in one commit with the tag `preregistration-us-v1-addendum-3`, **before the 2026 results are entered in the script**.
- The evaluation will report the SHA-256 of the script and of the results files, which the script prints. If the script has to be corrected after the results are entered, the change and its effect on H1–H3 will be declared.
- Third-party files are not republished. The results files record the source of each contest.
- Any later change is a new addendum, never an edit of this file.
