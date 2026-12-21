#!/bin/bash
set -euo pipefail

vllm serve lora_output_r16_a32/merged_model \
    --host 0.0.0.0 \
    --port 8000