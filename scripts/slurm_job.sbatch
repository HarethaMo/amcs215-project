#!/bin/bash
# Example Slurm job (adapt the resources to your cluster): runs MATH-500 with k = 2 samples and 16,384 tokens.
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
python starter/generate.py --data data/math500.jsonl --out runs/$NAME/math500.jsonl --baseline baseline/math500.jsonl.gz "$@"
