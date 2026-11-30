# AMCS 215 Final Project: Thinking Loops in Qwen3.5-0.8B

**Duration:** 2 weeks · **Deliverables:** a report (PDF) and your code

## The problem

[Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) is a small hybrid language model: 18 *Gated DeltaNet*
layers (linear attention with a matrix-valued recurrent state) interleaved with 6 *gated softmax-attention* layers.
In **thinking mode** it reasons inside `<think> … </think>` before it answers. Its model card warns that it "is more
prone to entering thinking loops […] which may prevent it from terminating generation properly".

We measured this with the recommended sampling parameters (`temperature=1.0, top_p=0.95, top_k=20,
presence_penalty=1.5`) and a budget of 16,384 generated tokens per answer:

| | MATH-500 (500 problems × 2) | `loop_test` (100 problems × 2) |
|---|---|---|
| accuracy | **9.1% ± 1.1** | **2.5% ± 1.1** |
| samples that did not finish within 16,384 tokens | 90.7% | 97.5% |
| samples that end in verbatim repetition | 3.6% | 2.0% |
| accuracy of the samples that did finish | 96.8% (93 of 1,000) | 100% (5 of 200) |
| mean generated tokens | 15,722 | 16,343 |

A larger budget helps little. On a 100-problem subset of MATH-500, doubling it to 32,768 tokens only raises accuracy
from 9.5% to 15% (85% still unfinished), and greedy decoding loops verbatim in 94% of the samples. On the same
subset the model scores 31% with thinking switched off (with Qwen's non-thinking sampling settings).

A generation that does not finish within the budget never states an answer, so it is wrong and it costs the full
budget. The model usually reaches a sensible answer and then keeps re-checking it, in different words, until the
budget runs out. Exact (verbatim) repetition is rare. See the examples in [`examples/`](examples/).

## Your tasks

1. **Explain the model.** Using `config.json` and the reference implementation
   (`python -c "import transformers.models.qwen3_5.modeling_qwen3_5 as m; print(m.__file__)"`), write the forward pass of
   the language model in mathematical notation, from token ids to the next-token distribution. Cover:
   - the embeddings and the tied output head, and RMSNorm;
   - the Gated DeltaNet layer: short convolution, normalised queries and keys, the gated delta-rule state update
     (interpreting it as online optimisation is a good exercise), and the output gate;
   - gated softmax attention: grouped-query attention, QK-norm, partial rotary embeddings, and the output gate;
   - the SwiGLU MLP and the layer layout;
   - the sampling procedure (temperature, top-k, top-p, presence penalty).

   Give tensor shapes and parameter counts, and the per-token compute and memory of each layer type (recurrent
   state vs. KV cache).
2. **Investigate the loops.** Reproduce and quantify them. When do they start, and what do they look like? Which
   problems trigger them? How do they depend on the sampling parameters and on the budget? What do token
   probabilities, entropies, hidden states or attention look like before and during a loop? State hypotheses and
   test them.
3. **Fix them.** Propose and implement your own fixes, motivated by your analysis, and explain mathematically why
   they should work. Any approach is allowed, for example:
   - *decoding:* sampling parameters, penalties or logit biases, loop detection with intervention, control of the
     thinking length;
   - *representations:* activation steering, directional ablation;
   - *training:* fine-tuning, preference optimisation (e.g. DPO), reinforcement learning, LoRA.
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

- **Test sets:** `data/math500.jsonl` (MATH-500) and `data/loop_test.jsonl` (easy-to-medium problems on which the
  model loops). Do not train or tune on them. For development, use `data/loop_dev.jsonl`, the
  [MATH training split](https://huggingface.co/datasets/EleutherAI/hendrycks_math) (remove the `loop_test` problems
  first; their ids are `train/<subject>/<row index>`), or any other data.
- **Fair comparison:** use the same budget as the baseline: at most **16,384 generated tokens** per sample
  (thinking plus answer) and **k = 2 samples per problem**, graded by `starter/score.py`. Everything else
  (prompt, decoding, hooks, weights, …) is up to you.
- **Report** accuracy ± standard error, the fraction of samples that did not finish, mean generated tokens, and the
  paired accuracy difference to the baseline (`python starter/score.py <run> --baseline <baseline run>`).
- **Baseline:** our baseline generations are in `baseline/`, so you can compare against them directly,
  e.g. `--baseline baseline/math500.jsonl.gz`. Numbers vary slightly with the GPU and numerical precision; to rerun
  the baseline on your own setup, use `sbatch scripts/slurm_job.sbatch baseline`.

## Setup

```bash
git clone <this repository> amcs215-project && cd amcs215-project
conda create -n amcs215 python=3.12 -y && conda activate amcs215
pip install -r requirements.txt
python starter/generate.py --data data/loop_dev.jsonl --limit 8 --out runs/smoke/loop_dev.jsonl   # smoke test
```

You need an NVIDIA GPU with at least 16 GB of memory. The first vLLM start on a new GPU spends a few minutes tuning
kernels; later starts are fast. The baseline is expensive because almost every sample uses the full budget (about
16 million generated tokens for MATH-500 with k = 2). A model that stops looping is much cheaper to evaluate. Develop
on small subsets (`--limit`, `--n 1`, a smaller `--max-new-tokens`). Results are written when a run finishes.

## Repository

```
data/       loop_dev.jsonl    100 problems for development
            loop_test.jsonl   100 problems, test set
            math500.jsonl     MATH-500, the main test set
examples/   ten looped baseline generations, one per file (README.md lists them; full texts in looped_responses.jsonl)
baseline/   our baseline generations for the three data files (*.jsonl.gz: the same fields as the output of
            starter/generate.py, plus `looped` = ends in verbatim repetition)
starter/    generate.py       runs the model on a data file with vLLM, grades it, prints the metrics
            score.py          answer grading and metrics; compares a run with the baseline
scripts/    slurm_job.sbatch  example Slurm job that runs both test sets
```

Every data file has the fields `id`, `problem`, `answer` (LaTeX), `subject` and `level` (1–5). `loop_dev` and
`loop_test` come from the MATH training split: we sampled 2 baseline solutions for 1,200 random problems and kept the
easy-to-medium ones (levels 1–3) for which neither sample finished, then split them at random into two sets of 100.
The baseline numbers above come from fresh samples, not from this screening. The MATH problems are from Hendrycks et
al., *Measuring Mathematical Problem Solving With the MATH Dataset* (NeurIPS 2021, MIT license); MATH-500 is the
test subset used by Lightman et al., *Let's Verify Step by Step* (2023).
