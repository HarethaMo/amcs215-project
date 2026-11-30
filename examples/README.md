# Looped generations (baseline)

Ten baseline generations (Qwen3.5-0.8B, thinking mode, recommended sampling parameters, 16,384-token budget) on
problems from the MATH training split. None of them finished, so none gave an answer. The first five end in verbatim
repetition; the last five keep reasoning in circles without exact repetition (the more common case). Full texts
and statistics are in [`looped_responses.jsonl`](looped_responses.jsonl).

| file | problem | level | answer | verbatim cycle |
|---|---|---|---|---|
| [01_prealgebra.md](01_prealgebra.md) | `train/prealgebra/76` | 2 | $8$ | 1 word from token 6,982 |
| [02_number_theory.md](02_number_theory.md) | `train/number_theory/454` | 1 | $2100$ | long repeated passages |
| [03_counting_and_probability.md](03_counting_and_probability.md) | `train/counting_and_probability/574` | 2 | $210$ | 30 words from token 9,044 |
| [04_algebra.md](04_algebra.md) | `train/algebra/1214` | 3 | $(x+1)(x+2)$ | 2 words from token 9,682 |
| [05_number_theory.md](05_number_theory.md) | `train/number_theory/861` | 2 | $2149$ | 26 words from token 2,826 |
| [06_algebra.md](06_algebra.md) | `train/algebra/1680` | 2 | $-14$ | none |
| [07_counting_and_probability.md](07_counting_and_probability.md) | `train/counting_and_probability/157` | 3 | $5$ | none |
| [08_geometry.md](08_geometry.md) | `train/geometry/231` | 2 | $(0,6)$ | none |
| [09_intermediate_algebra.md](09_intermediate_algebra.md) | `train/intermediate_algebra/1092` | 3 | $-6$ | none |
| [10_number_theory.md](10_number_theory.md) | `train/number_theory/167` | 3 | $12$ | none |
