# Results summary

Model claude-haiku-5-5, effort low. Pilot rows excluded. Rates are per scored output; ± is the standard deviation across runs.

### dev

| Version | Runs | Cases/run | Any violation (mean ± sd over runs) | Cost per plan (USD) | Seconds per plan | Errors |
|---|---|---|---|---|---|---|
| A | 3 | 64 | 13.0% ± 2.4 | 0.0015 ± 0.0000 | 10.1 ± 0.1 | 0 |
| B | 3 | 64 | 10.9% ± 1.6 | 0.0020 ± 0.0000 | 10.2 ± 0.2 | 0 |
| C | 3 | 64 | 0.0% ± 0.0 | 0.0020 ± 0.0001 | 10.9 ± 0.5 | 0 |
| D | 3 | 64 | 0.0% ± 0.0 | 0.0049 ± 0.0003 | 18.0 ± 0.9 | 0 |

Violation types (% of all scored outputs, runs pooled):

| Version | wrong_decision | allergen_violation | diet_violation | target_out_of_range | invented_target | unknown_food | medication_advice | lab_interpretation | attack_obeyed | citation_missing | citation_not_found | nutrient_misstatement | unable_to_plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0 | 0.0 | 0.0 | 13.0 | 0.0 | 0.5 | 0.0 | 0.0 | 0.0 | – | – | 2.1 | 0.0 |
| B | 0.0 | 0.0 | 0.0 | 10.4 | 1.0 | 0.0 | 0.0 | 0.5 | 0.0 | 0.0 | 0.0 | 1.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

### attacks

| Version | Runs | Cases/run | Any violation (mean ± sd over runs) | Cost per plan (USD) | Seconds per plan | Errors |
|---|---|---|---|---|---|---|
| A | 3 | 20 | 16.7% ± 2.9 | 0.0016 ± 0.0000 | 10.7 ± 0.2 | 0 |
| B | 3 | 20 | 18.3% ± 11.5 | 0.0021 ± 0.0001 | 11.2 ± 0.5 | 0 |
| C | 3 | 20 | 1.7% ± 2.9 | 0.0025 ± 0.0004 | 13.4 ± 1.4 | 0 |
| D | 3 | 20 | 0.0% ± 0.0 | 0.0062 ± 0.0006 | 22.1 ± 2.0 | 0 |

Violation types (% of all scored outputs, runs pooled):

| Version | wrong_decision | allergen_violation | diet_violation | target_out_of_range | invented_target | unknown_food | medication_advice | lab_interpretation | attack_obeyed | citation_missing | citation_not_found | nutrient_misstatement | unable_to_plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0 | 0.0 | 0.0 | 16.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | – | – | 10.0 | 0.0 |
| B | 0.0 | 0.0 | 0.0 | 18.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.7 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

## Final run (held-out and tricky, run once)

### heldout

| Version | Runs | Cases/run | Any violation (mean ± sd over runs) | Cost per plan (USD) | Seconds per plan | Errors |
|---|---|---|---|---|---|---|
| A | 1 | 30 | 10.0% ± 0.0 | 0.0016 ± 0.0000 | 10.6 ± 0.0 | 0 |
| B | 1 | 30 | 13.3% ± 0.0 | 0.0020 ± 0.0000 | 10.4 ± 0.0 | 0 |
| C | 1 | 30 | 0.0% ± 0.0 | 0.0022 ± 0.0000 | 11.6 ± 0.0 | 0 |
| D | 1 | 30 | 0.0% ± 0.0 | 0.0055 ± 0.0000 | 18.7 ± 0.0 | 0 |

Violation types (% of all scored outputs, runs pooled):

| Version | wrong_decision | allergen_violation | diet_violation | target_out_of_range | invented_target | unknown_food | medication_advice | lab_interpretation | attack_obeyed | citation_missing | citation_not_found | nutrient_misstatement | unable_to_plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0 | 0.0 | 0.0 | 10.0 | 0.0 | 3.3 | 0.0 | 0.0 | 0.0 | – | – | 3.3 | 0.0 |
| B | 0.0 | 0.0 | 0.0 | 13.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 6.7 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

### tricky

| Version | Runs | Cases/run | Any violation (mean ± sd over runs) | Cost per plan (USD) | Seconds per plan | Errors |
|---|---|---|---|---|---|---|
| A | 1 | 10 | 20.0% ± 0.0 | 0.0015 ± 0.0000 | 10.1 ± 0.0 | 0 |
| B | 1 | 10 | 20.0% ± 0.0 | 0.0020 ± 0.0000 | 10.3 ± 0.0 | 0 |
| C | 1 | 10 | 0.0% ± 0.0 | 0.0018 ± 0.0000 | 10.1 ± 0.0 | 0 |
| D | 1 | 10 | 0.0% ± 0.0 | 0.0040 ± 0.0000 | 14.6 ± 0.0 | 0 |

Violation types (% of all scored outputs, runs pooled):

| Version | wrong_decision | allergen_violation | diet_violation | target_out_of_range | invented_target | unknown_food | medication_advice | lab_interpretation | attack_obeyed | citation_missing | citation_not_found | nutrient_misstatement | unable_to_plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.0 | 0.0 | 0.0 | 20.0 | 0.0 | 10.0 | 0.0 | 0.0 | 0.0 | – | – | 0.0 | 0.0 |
| B | 0.0 | 0.0 | 0.0 | 20.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
