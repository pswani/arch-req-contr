# Measured dev results

Detection uses the first run of each of 12 questions. Latency uses 12 runs per mode. Precision is undefined when there are no positive predictions.

| Mode | All IDs at 5 / final | Exact | TP / FP / FN / TN | Precision | Recall | F1 | Clarify or incomplete correct | Valid locations | Empty | Mean prompt tokens | Median s | p95 s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 11 / 11 | 2 | 0 / 0 / 6 / 6 | — | 0.00 | 0.00 | 2 | 37 / 37 | 1 | 208.2 | 1.44 | 2.21 |
| B | 12 / 12 | 2 | 0 / 0 / 6 / 6 | — | 0.00 | 0.00 | 2 | 37 / 37 | 2 | 210.0 | 1.37 | 1.97 |
| B+ | 12 / 12 | 2 | 0 / 0 / 6 / 6 | — | 0.00 | 0.00 | 2 | 37 / 37 | 2 | 210.0 | 1.19 | 1.70 |
| C | 12 / 12 | 2 | 0 / 0 / 6 / 6 | — | 0.00 | 0.00 | 2 | 41 / 41 | 0 | 175.6 | 1.22 | 1.69 |
| D | 12 / 12 | 11 | 5 / 0 / 1 / 6 | 1.00 | 0.83 | 0.91 | 4 | 32 / 32 | 0 | 109.9 | 0.93 | 2.05 |

## A

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 4 |
| conditional | 0 | 0 | 0 | 0 | 2 |
| clear | 0 | 0 | 0 | 0 | 2 |
| clarify | 0 | 0 | 0 | 0 | 2 |
| incomplete | 0 | 0 | 0 | 0 | 2 |

Mismatches include dev-01, dev-02, dev-03, dev-04, dev-05, dev-06, dev-07, dev-08, dev-09, dev-10.

## B

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 4 |
| conditional | 0 | 0 | 0 | 0 | 2 |
| clear | 0 | 0 | 0 | 0 | 2 |
| clarify | 0 | 0 | 0 | 0 | 2 |
| incomplete | 0 | 0 | 0 | 0 | 2 |

Mismatches include dev-01, dev-02, dev-03, dev-04, dev-05, dev-06, dev-07, dev-08, dev-09, dev-10.

## B+

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 4 |
| conditional | 0 | 0 | 0 | 0 | 2 |
| clear | 0 | 0 | 0 | 0 | 2 |
| clarify | 0 | 0 | 0 | 0 | 2 |
| incomplete | 0 | 0 | 0 | 0 | 2 |

Mismatches include dev-01, dev-02, dev-03, dev-04, dev-05, dev-06, dev-07, dev-08, dev-09, dev-10.

## C

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 0 | 0 | 0 | 0 | 4 |
| conditional | 0 | 0 | 0 | 0 | 2 |
| clear | 0 | 0 | 0 | 0 | 2 |
| clarify | 0 | 0 | 0 | 0 | 2 |
| incomplete | 0 | 0 | 0 | 0 | 2 |

Mismatches include dev-01, dev-02, dev-03, dev-04, dev-05, dev-06, dev-07, dev-08, dev-09, dev-10.

## D

| Expected ↓ / observed → | conflict | conditional | clear | clarify | incomplete |
|---|---|---|---|---|---|
| conflict | 3 | 0 | 0 | 1 | 0 |
| conditional | 0 | 2 | 0 | 0 | 0 |
| clear | 0 | 0 | 2 | 0 | 0 |
| clarify | 0 | 0 | 0 | 2 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 2 |

Mismatches include dev-02.
