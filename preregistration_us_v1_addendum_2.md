# US Pre-registration v1, Addendum 2: record of the final capture and expected values

_DRAFT of 2026-11-03; it counts only once deposited (commit with a server-side timestamp) **before any 2026 US election result is seen**. It is a **new file**: it does not replace or alter `preregistration_us_v1.md` (SHA-256 `ce202bc0621efb321816…`, tag `preregistration-us-v1`), Addendum 1 (SHA-256 `5848239111f6…`, tag `preregistration-us-v1-addendum-1`), the frozen scripts or the frozen reference outputs. Hypotheses H1–H7, the outcome rule, the null parameters, the fundamentals reference and the interpretation rules are **unchanged**._

## 1. The final capture (Addendum 1, Section 2)

Taken on 2026-11-03 at 06:25 (-03) = 09:25 UTC, with `capture_split_ticket.sh` (fresh `?v=`), before the cut-off of 2026-11-03 11:00 UTC. For both files the MD5 of the download equals the server's `ETag`.

| | Chart | Full URL used | Downloaded (-03 / UTC) | Last-Modified (GMT) | ETag (= MD5) | Bytes | SHA-256 |
|---|---|---|---|---|---|---|---|
| House | `Cy0fK` | `https://static.dwcdn.net/data/Cy0fK.csv?v=1793697951141` | 2026-11-03 06:25:51 / 09:25:51 | Tue, 03 Nov 2026 04:06:45 | `00df3f09d1d5785656d918f4a6af6d42` | 43711 | `760da5fbc428e2a1cf56979a07d7e005aadf064fd025a15c3ebd8cfa1026cdf2` |
| Senate | `g4hHM` | `https://static.dwcdn.net/data/g4hHM.csv?v=1793697951655` | 2026-11-03 06:25:52 / 09:25:52 | Tue, 03 Nov 2026 03:58:41 | `02d161a9718d137cd2607b0243d174d9` | 3688 | `3086411f58382aa2ce1ba5a04dbb26d6b530f08081759ac9b33188390b0002f6` |

**Check at the cut-off.** A header-only request (`HEAD`, fresh `?v=`) at 2026-11-03 11:01 UTC returned the same `Last-Modified` and `ETag` for both charts. No version was published between the capture and the cut-off, so these files are the **latest version published before 2026-11-03 11:00 UTC** and are the final capture.

**Deviation from the expected timing, declared.** Addendum 1 expected the refresh of 2026-11-02 at about 18:00 (-03). The charts were instead refreshed at about 20:15 UTC on 2 November (17:15 -03) and again at about 04:00–04:07 UTC on 3 November (01:00–01:07 -03). As provided in Addendum 1, the latest `Last-Modified` before the cut-off counts, so the files of 3 November 04:06:45 / 03:58:41 GMT are the final ones.

## 2. Interim capture of 2026-11-02 (exploratory; not used for H1–H3)

House `Cy0fK` and Senate `g4hHM`, `Last-Modified` 2026-11-02 20:15:17 and 20:15:16 GMT, downloaded 2026-11-02 19:31 (-03); SHA-256 `6007febb81dae88d…` (House, 43708 bytes) and `f3524ba19a94835f…` (Senate, 3685 bytes). Expected D seats 239.3 (House) and 18.7 (Senate); (α−β)_cal −0.0059 and −0.0235.

## 3. Expected values (frozen script, outcome-blind)

Computed with `code/us_expected_splitticket_2026.py 2026-11-03` (seed 57, B = 5000; null parameters unchanged: House ρ = (0.12, 0.02), Senate (0.005, 0)) on the files above, before any 2026 result is seen. The reference model was **not** recomputed.

| | n | Σp (expected D seats) | BS_cal | α_cal | β_cal | (α−β)_cal | p ∈ {0,1} | 0.05<p<0.95 |
|---|---|---|---|---|---|---|---|---|
| House | 435 | 239.4 | 0.0330 | 0.0304 | 0.0362 | −0.0058 | 311 | 77 |
| Senate | 35 | 18.8 | 0.0641 | 0.0529 | 0.0770 | −0.0241 | 16 | 14 |

Simulated distribution of the statistics under the calibration null [5%; 50%; 95%]:

| | Null | α | β | α−β | BS | BS/BS_cal | D seats |
|---|---|---|---|---|---|---|---|
| House | independent | [0.0205; 0.0299; 0.0414] | [0.0250; 0.0361; 0.0481] | [−0.0229; −0.0060; 0.0110] | [0.0260; 0.0327; 0.0409] | [0.79; 0.99; 1.24] | [233; 239; 246] |
| House | correlated | [0.0120; 0.0282; 0.0541] | [0.0146; 0.0345; 0.0607] | [−0.0474; −0.0064; 0.0367] | [0.0255; 0.0326; 0.0418] | [0.77; 0.99; 1.27] | [224; 239; 255] |
| Senate | independent | [0.0165; 0.0468; 0.0999] | [0.0171; 0.0723; 0.1357] | [−0.0971; −0.0192; 0.0546] | [0.0336; 0.0611; 0.1051] | [0.52; 0.95; 1.64] | [16; 19; 21] |
| Senate | correlated | [0.0162; 0.0467; 0.1024] | [0.0171; 0.0728; 0.1390] | [−0.0995; −0.0219; 0.0518] | [0.0336; 0.0616; 0.1062] | [0.52; 0.96; 1.66] | [16; 19; 21] |

Script output: `outputs_local/expected_2026-11-03.txt` (kept locally; the numbers are reproduced above).

## 4. Knowledge state at the time of this addendum

No 2026 US election result has been seen. Seen: the captures listed in v1 and Addendum 1 and the interim capture of 2026-11-02 (Section 2).

## 5. Integrity and deposit

- Intended deposit: `preregistration_us_v1_addendum_2.md` and `preregistration_us_v1_addendum_2.sha256` in this repository, commit and tag `preregistration-us-v1-addendum-2`, **before any 2026 result is seen**.
- Third-party files are not republished; only hashes appear here. The files themselves are kept in the private data repository.
- Any later change is a new addendum, never an edit of this file.
