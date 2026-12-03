# DataLens DEV evaluation

101 fields, 6 datasets; 12 data files verified. Gold Set provisional, not legal certification.

Bootstrap: 500, paired by dataset. Few independent datasets: intervals are descriptive, ECE unstable. Coverage at 95% is descriptive, not a validated threshold.

Calibration target: strict. Confidence missing is excluded from calibration only; see confidence coverage. Missing predictions count against full-denominator accuracy and recall. Entire unsupported layers are n/a.

| Metric | Release11_local |
|---|---|
| accuracy_lenient | 0.5941 [0.502, 0.689] |
| accuracy_strict | 0.5644 [0.490, 0.644] |
| automatic_accuracy_lenient | 1.0000 [1.000, 1.000] |
| automatic_accuracy_strict | 1.0000 |
| automation_rate | 0.1980 [0.055, 0.369] |
| brier | 0.1065 [0.077, 0.133] |
| category_accuracy | 0.6634 [0.540, 0.772] |
| confidence_coverage | 1.0000 |
| coverage_at_95acc | 0.2376 [0.000, 0.554] |
| direct_identifier_detected_any | 0.7727 |
| direct_identifier_recall_strict | 0.6818 [0.436, 0.911] |
| ece_10bin | 0.0879 [0.048, 0.142] |
| ece_adaptive5 | 0.0679 |
| hard_negative_false_alarm_rate | 0.5000 [0.000, 1.000] |
| hard_negative_prediction_coverage | 0.7500 |
| macro_f1_strict | 0.4244 [0.385, 0.490] |
| ndmo_accuracy_given_semantic_ok | 0.8113 |
| ndmo_accuracy_scored_subset | 0.7765 [0.506, 0.959] |
| ndmo_end_to_end_accuracy | 0.5059 |
| ndmo_majority_baseline | 0.9059 |
| ndmo_precision_public | 1.0000 |
| ndmo_precision_restricted | 0.9701 |
| ndmo_prediction_coverage | 1.0000 |
| ndmo_public_precision | 1.0000 |
| ndmo_public_recall | 0.1250 |
| ndmo_recall_public | 0.1250 |
| ndmo_recall_restricted | 0.8442 |
| ndmo_scored_n | 85 |
| ndmo_support_public | 8 |
| ndmo_support_restricted | 77 |
| pdpl_accuracy_4class | 0.7129 [0.470, 0.933] |
| pdpl_accuracy_given_semantic_ok | 0.8000 |
| pdpl_coverage | 0.8317 |
| pdpl_end_to_end_accuracy | 0.4752 |
| pdpl_majority_baseline | 0.5545 |
| pdpl_precision_not_personal | 0.5000 |
| pdpl_precision_personal_direct | 0.9375 |
| pdpl_precision_personal_indirect | 0.9020 |
| pdpl_precision_sensitive_personal | 1.0000 |
| pdpl_recall_not_personal | 0.3750 |
| pdpl_recall_personal_direct | 0.6818 |
| pdpl_recall_personal_indirect | 0.8214 |
| pdpl_recall_sensitive_personal | 0.7143 |
| pdpl_support_not_personal | 16 |
| pdpl_support_personal_direct | 22 |
| pdpl_support_personal_indirect | 56 |
| pdpl_support_sensitive_personal | 7 |
| personal_f1 | 0.8917 [0.696, 0.990] |
| personal_precision | 0.9722 |
| personal_recall | 0.8235 |
| pii_recall_direct_plus_sensitive | 0.8276 |
| privacy_correct_no_review_rate | 0.2353 |
| privacy_overreview_rate | 0.7647 |
| privacy_review_recall | 1.0000 [1.000, 1.000] |
| privacy_routing_coverage | 1.0000 |
| review_decision_coverage | 1.0000 |
| review_recall_semantic | 0.8889 [0.667, 1.000] |
| semantic_prediction_coverage | 1.0000 |
| sensitive_recall | 0.7143 |
| unneeded_review_rate | 0.4239 |
| unsafe_automation_among_auto | 0.0000 |
| unsafe_automation_rate | 0.0000 [0.000, 0.000] |
