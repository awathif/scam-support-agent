# Time saved

This estimate covers a night-time case that ends with a successful temporary hold after staff approval. Annex A9 supplies the current first human response time of 180 minutes at night (25 minutes by day). The remaining manual step times are assumptions. The after figures are medians from the two Luna practice cases where an approved A-04 proposal matched a successful human A-04 action at the same simulator minute for the same transaction. Both cases started on the night shift. [Luna practice evidence](../results/README.md)

| Step | Before (minutes) | After (simulator minutes) |
| --- | ---: | ---: |
| Wait for first human response before manual intake | 180 | 0 at simulator minute resolution |
| Intake and verification | 3 assumed | 1.5 from case start to verification |
| Investigate and prepare hold | 4 assumed | 0 from verification to proposal at minute resolution |
| Wait for reviewer, assess and approve | 3 assumed for the manual reviewer step | 7.5 from proposal to recorded decision, including queue time |
| Apply protective hold after decision | Same step as approval assumed | 0 at minute resolution |
| **First message to hold** | **190 estimated** | **9 measured median** |

**Estimated saving for this path is 181 minutes (95.3%).** Individual start-to-hold observations were 8 and 10 simulated minutes. The 3.231-second maximum first reply and 0.623-second investigation p95 show wall-clock processing separately. They are already inside the steps above and cannot be added to the simulated minutes.

This estimate selects successful linked holds. Across the five Luna approvals with decision timestamps, the proposal-to-decision median was 12 simulated minutes and the maximum 426. Three approved proposals lacked a matched successful hold using the same-transaction and same-minute rule. The separate local-only sample had nine matched holds with a median of five simulated minutes from case start to hold. The simulator records queue and reviewer elapsed time together. Active staff minutes, typical daytime savings and end-to-end closure time for other paths remain unmeasured. [Evaluation and reproduction commands](EVALUATION.md)
