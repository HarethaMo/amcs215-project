"""Run Qwen3.5-0.8B in thinking mode on a set of math problems (with vLLM), grade the answers and print the metrics.

    # baseline on a test set (the defaults are the baseline settings)
    python starter/generate.py --data data/loop_test.jsonl --out runs/baseline/loop_test.jsonl

    # quick check on a few dev problems
    python starter/generate.py --data data/loop_dev.jsonl --out runs/smoke/loop_dev.jsonl --limit 8 --n 1 --max-new-tokens 4096

    # your own checkpoint or sampling parameters, compared with our baseline
    python starter/generate.py --data data/loop_test.jsonl --out runs/mine/loop_test.jsonl \
        --model path/to/checkpoint --temperature 0.6 --baseline baseline/loop_test.jsonl.gz

The output has one JSON line per sample: the problem, the response (thinking + answer), the number of generated
tokens, the finish reason ("stop", or "length" if it ran out of tokens), the extracted answer and whether it is correct.
"""
import argparse
import json
import os
from pathlib import Path

import torch

from score import grade, read_jsonl, summary

os.environ.setdefault("TRITON_CACHE_AUTOTUNING", "1")  # reuse vLLM's kernel tuning across runs (faster start-up)

MODEL = "Qwen/Qwen3.5-0.8B"
INSTRUCTION = "Please reason step by step, and put your final answer within \\boxed{}."
STOP_TOKEN_IDS = [248046, 248044]  # <|im_end|>, <|endoftext|>


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", required=True, help="JSONL file with the fields id, problem, answer")
    p.add_argument("--out", required=True, help="output JSONL file (one line per sample)")
    p.add_argument("--model", default=MODEL, help="Hugging Face model id or local checkpoint directory")
    p.add_argument("--n", type=int, default=2, help="samples per problem")
    p.add_argument("--max-new-tokens", type=int, default=16384)
    # Qwen's recommended sampling parameters for thinking mode = the baseline
    p.add_argument("--temperature", type=float, default=1.0)
    p.add_argument("--top-p", type=float, default=0.95)
    p.add_argument("--top-k", type=int, default=20)
    p.add_argument("--presence-penalty", type=float, default=1.5)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--limit", type=int, help="only use the first N problems")
    p.add_argument("--baseline", help="baseline generations for a paired comparison, e.g. baseline/loop_test.jsonl.gz")
    args = p.parse_args()

    from vllm import LLM, SamplingParams

    problems = read_jsonl(args.data)[: args.limit]
    # bfloat16 needs a GPU with compute capability >= 8.0 (A100, H100, RTX 30xx/40xx); older GPUs (V100, T4) use float16.
    dtype = "bfloat16" if torch.cuda.get_device_capability()[0] >= 8 else "float16"
    llm = LLM(model=args.model, dtype=dtype, seed=args.seed, max_model_len=args.max_new_tokens + 2048,
              language_model_only=True)  # the checkpoint also has a vision encoder, which we do not need

    # Chat prompt in thinking mode: it ends with "<|im_start|>assistant\n<think>\n".
    tokenizer = llm.get_tokenizer()
    prompts = [tokenizer.apply_chat_template([{"role": "user", "content": f"{prob['problem']}\n{INSTRUCTION}"}],
                                             tokenize=False, add_generation_prompt=True, enable_thinking=True)
               for prob in problems]
    params = SamplingParams(n=args.n, max_tokens=args.max_new_tokens, temperature=args.temperature,
                            top_p=args.top_p, top_k=args.top_k, presence_penalty=args.presence_penalty,
                            stop_token_ids=STOP_TOKEN_IDS)
    outputs = llm.generate(prompts, params)

    records = []
    for prob, out in zip(problems, outputs):
        for j, sample in enumerate(out.outputs):
            pred, correct = grade(sample.text, prob["answer"])
            records.append({**prob, "sample": j, "response": sample.text, "num_tokens": len(sample.token_ids),
                            "finish_reason": sample.finish_reason, "pred": pred, "correct": correct})
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(args.out)
    print(summary(records, read_jsonl(args.baseline) if args.baseline else None))


if __name__ == "__main__":
    main()
