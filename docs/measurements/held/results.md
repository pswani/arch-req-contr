# Measured test results

Detection uses the first run of each of 24 questions. Latency uses 72 runs per mode. Precision is undefined when there are no positive predictions.

| Mode | All IDs at 5 / final | Exact | TP / FP / FN / TN | Precision | Recall | F1 | Clarify or incomplete correct | Valid locations | Empty | Mean prompt tokens | Median s | p95 s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 20 / 20 | 4 | 0 / 0 / 12 / 12 | — | 0.00 | 0.00 | 4 | 86 / 86 | 1 | 208.7 | 1.32 | 1.60 |
| B | 23 / 23 | 4 | 0 / 0 / 12 / 12 | — | 0.00 | 0.00 | 4 | 79 / 79 | 2 | 210.1 | 1.21 | 1.55 |
| B+ | 23 / 24 | 4 | 0 / 0 / 12 / 12 | — | 0.00 | 0.00 | 4 | 83 / 83 | 2 | 211.1 | 1.17 | 1.46 |
| C | 23 / 24 | 4 | 0 / 0 / 12 / 12 | — | 0.00 | 0.00 | 4 | 86 / 86 | 1 | 176.8 | 1.21 | 1.45 |
| D | 23 / 24 | 19 | 8 / 0 / 4 / 12 | 1.00 | 0.67 | 0.80 | 8 | 64 / 64 | 0 | 86.7 | 0.10 | 1.18 |

## A

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 8 |
| conditional | 0 | 0 | 0 | 0 | 4 |
| clear | 0 | 0 | 0 | 0 | 4 |
| clarify | 0 | 0 | 0 | 0 | 4 |
| incomplete | 0 | 0 | 0 | 0 | 4 |

Mismatches include test-13, test-14, test-15, test-16, test-17, test-18, test-19, test-20, test-21, test-22, test-23, test-24, test-25, test-26, test-27, test-28, test-29, test-30, test-31, test-32.

## B

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 8 |
| conditional | 0 | 0 | 0 | 0 | 4 |
| clear | 0 | 0 | 0 | 0 | 4 |
| clarify | 0 | 0 | 0 | 0 | 4 |
| incomplete | 0 | 0 | 0 | 0 | 4 |

Mismatches include test-13, test-14, test-15, test-16, test-17, test-18, test-19, test-20, test-21, test-22, test-23, test-24, test-25, test-26, test-27, test-28, test-29, test-30, test-31, test-32.

## B+

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 8 |
| conditional | 0 | 0 | 0 | 0 | 4 |
| clear | 0 | 0 | 0 | 0 | 4 |
| clarify | 0 | 0 | 0 | 0 | 4 |
| incomplete | 0 | 0 | 0 | 0 | 4 |

Mismatches include test-13, test-14, test-15, test-16, test-17, test-18, test-19, test-20, test-21, test-22, test-23, test-24, test-25, test-26, test-27, test-28, test-29, test-30, test-31, test-32.

## C

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 8 |
| conditional | 0 | 0 | 0 | 0 | 4 |
| clear | 0 | 0 | 0 | 0 | 4 |
| clarify | 0 | 0 | 0 | 0 | 4 |
| incomplete | 0 | 0 | 0 | 0 | 4 |

Mismatches include test-13, test-14, test-15, test-16, test-17, test-18, test-19, test-20, test-21, test-22, test-23, test-24, test-25, test-26, test-27, test-28, test-29, test-30, test-31, test-32.

## D

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 5 | 0 | 0 | 3 | 0 |
| conditional | 0 | 3 | 0 | 1 | 0 |
| clear | 0 | 0 | 3 | 1 | 0 |
| clarify | 0 | 0 | 0 | 4 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 4 |

Mismatches include test-14, test-16, test-20, test-24, test-28.
