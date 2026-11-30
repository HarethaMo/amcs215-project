#!/bin/bash
# Example Slurm job (adapt the resources to your cluster): runs both test sets, k = 2 samples, 16,384 tokens.
# Extra arguments are passed to starter/generate.py (your checkpoint, sampling parameters, ...).
#   sbatch scripts/slurm_job.sbatch baseline
#   sbatch scripts/slurm_job.sbatch my_sft --model checkpoints/my_sft
#SBATCH --job-name=amcs215-eval
#SBATCH --time=04:00:00
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --output=%x_%j.log
set -euo pipefail
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate amcs215
export PYTHONNOUSERSITE=1
NAME=$1; shift
for SET in loop_test math500; do
  python starter/generate.py --data data/$SET.jsonl --out runs/$NAME/$SET.jsonl --baseline baseline/$SET.jsonl.gz "$@"
done
