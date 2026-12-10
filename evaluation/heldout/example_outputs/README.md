# Example outputs: held-out test run (RP6530-2101, 2026-12-10)

Outputs of the full agent for the 7 test tables, copied from the reported run (same run as `evaluation/results/`).

Per table:
- `Generated_TFL_<id>.docx`: the generated editable Word shell
- `Claims_and_Evidence.json`: retrieved SAP chunks, extracted claims with verbatim quotes, quote checks and reviewer ratings
- `Adapted_Shell_Spec.json`: the Shell Spec v3.0 that was rendered
- `Adaptation_Audit.json`: source of every cell (SAP claim, study profile or KB default)
- `Generation_Summary.json`: status, counts of bindings, KB defaults and open questions

`Study_Profile_RP6530-2101.json`: treatment groups, visits and analysis sets extracted once for the SAP.
