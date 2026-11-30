# AMCS 215 Final Project: Thinking Loops in Qwen3.5-0.8B

**Duration:** 2 weeks · **Deliverables:** a report (PDF) and your code

## The problem

[Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) is a small hybrid language model: 18 *Gated DeltaNet*
layers (linear attention with a matrix-valued recurrent state) interleaved with 6 *gated softmax-attention* layers.
In **thinking mode** it reasons inside `<think> … </think>` before it answers. Its model card warns that it "is more
prone to entering thinking loops […] which may prevent it from terminating generation properly".

We measured this with the recommended sampling parameters (`temperature=1.0, top_p=0.95, top_k=20,
presence_penalty=1.5`) and a budget of 16,384 generated tokens per answer:

| MATH-500 (500 problems × 2 samples) | |
|---|---|
| accuracy | **9.1% ± 1.1** |
| samples that did not finish within 16,384 tokens | 90.7% |
| accuracy of the samples that did finish | 96.8% (93 of 1,000) |
| mean generated tokens | 15,722 |

The model achieves high accuracy on problems where thinking terminates correctly, but for most cases, the model gets stuck during reasoning.

A generation that does not finish within the budget never states an answer, so it is wrong and it costs the full budget. The model usually reaches a sensible answer and then keeps re-checking it, in different words, until the budget runs out. Exact (verbatim) repetition is rare. See the examples in [`examples/`](examples/).

## Your tasks

1. **Explain the model.** Using `config.json` and the reference implementation
   (`python -c "import transformers.models.qwen3_5.modeling_qwen3_5 as m; print(m.__file__)"`), write the forward pass of
   the language model in mathematical notation, from token ids to the next-token distribution. Give tensor shapes and parameter counts too.
2. **Investigate the loops.** Reproduce and quantify them. When do they start, and what do they look like? Which
   problems trigger them? How do they depend on the sampling parameters and on the budget? What do token
   probabilities, entropies, hidden states or attention look like before and during a loop? State hypotheses and
   test them.
3. **Fix them.** Propose and implement your own fixes, motivated by your analysis, and explain mathematically why
   they should work. Any approach is allowed, for example:
   - *decoding:* sampling parameters, penalties, loop detection with intervention, control of the
     thinking length;
   - *representations:* activation steering, directional ablation;
   - *training:* fine-tuning, LoRA.

4. **Evaluate** your fixes against the baseline. The goal is a **significant improvement in math accuracy**, not only
   fewer loops. Also report what your fixes cost (tokens, compute) and any side effects.

## Report

A PDF with:

1. the model in mathematical notation;
2. your analysis of the loops;
3. your methods and why they should work;
4. results with standard errors and paired comparisons to the baseline;
5. limitations.

Every number must be reproducible with the code you hand in. Add a short list of the commands.

## Evaluation

- **Test set:** `data/math500.jsonl` (MATH-500). Do not train or tune on it. For development and training you can
  use any other data you like, e.g. the [MATH training split](https://huggingface.co/datasets/EleutherAI/hendrycks_math).
- **Fair comparison:** use the same budget as the baseline: at most **16,384 generated tokens** per sample
  (thinking plus answer) and **k = 2 samples per problem**, graded by `starter/score.py`. Everything else
  (prompt, decoding, hooks, weights, …) is up to you.
- **Report** accuracy ± standard error, the fraction of samples that did not finish, mean generated tokens, and the
  paired accuracy difference to the baseline (`python starter/score.py <run> --baseline <baseline run>`).
- **Baseline:** our baseline generations are in `baseline/math500.jsonl.gz`, so you can compare against them
  directly (`--baseline baseline/math500.jsonl.gz`). Numbers vary slightly with the GPU and numerical precision; to
  rerun the baseline on your own setup, use `sbatch scripts/slurm_job.sbatch baseline`.

## Setup

```bash
git clone https://github.com/HarethaMo/amcs215-project.git amcs215-project && cd amcs215-project
conda create -n amcs215 python=3.12 -y && conda activate amcs215
pip install -r requirements.txt
python starter/generate.py --data data/math500.jsonl --limit 8 --out runs/smoke/math500.jsonl   # smoke test
```

You need an NVIDIA GPU with at least 16 GB of memory. The first vLLM start on a new GPU spends a few minutes tuning
kernels; later starts are fast. The baseline is expensive because almost every sample uses the full budget (about
16 million generated tokens for MATH-500 with k = 2). A model that stops looping is much cheaper to evaluate. Develop
on small subsets (`--limit`, `--n 1`, a smaller `--max-new-tokens`). Results are written when a run finishes.

## Repository

```
data/       math500.jsonl     MATH-500: 500 problems with the fields id, problem, answer (LaTeX), subject, level (1–5)
examples/   ten looped baseline generations, one per file (README.md lists them; full texts in looped_responses.jsonl)
baseline/   math500.jsonl.gz  our baseline generations (same format as the output of starter/generate.py)
starter/    generate.py       runs the model on a data file with vLLM, grades it, prints the metrics
            score.py          answer grading and metrics; compares a run with the baseline
scripts/    slurm_job.sbatch  example Slurm job that runs MATH-500
```

MATH-500 is the test subset of MATH used by Lightman et al., *Let's Verify Step by Step* (2023). The MATH problems
are from Hendrycks et al., *Measuring Mathematical Problem Solving With the MATH Dataset* (NeurIPS 2021, MIT license).
