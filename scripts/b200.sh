#!/usr/bin/env bash
# Run the metrics pipeline (scripts 01-07) end to end on a UCloud node with two B200 GPUs.
#   bash scripts/b200.sh setup   environments and model downloads (ephemeral: /home/ucloud)
#   bash scripts/b200.sh run     01 on CPU, then two GPU chains in parallel:
#                                GPU 0: 02 QZhou -> 03 CISR -> 07 wording;  GPU 1: 04 cross-story -> 05 novelty -> 06 phi
# Environments (as on the VM, lang/grid/setup_grid.sh, 22 Nov 2026):
#   penpal  torch (cu130), transformers >= 5.19, sentence-transformers, spaCy 3.8 + en_core_web_sm  (01, 03-07)
#   embed   transformers == 4.51.1, sentence-transformers == 4.1.0  (02: QZhou is degenerate under transformers 5)
# Logs go to logs/ in the repo root.
set -uo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_CACHE=/home/ucloud/hf_cache HF_HOME=/home/ucloud/hf_home HF_HUB_ENABLE_HF_TRANSFER=0
# Gemma's 262k-token vocabulary makes the logits large: batch 8 on whole-story pairs ran into the memory limit
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
E=/home/ucloud/envs; L=logs; mkdir -p $E $HF_HUB_CACHE $HF_HOME $L

setup() {
  uv venv -q -p 3.12 $E/dl && VIRTUAL_ENV=$E/dl uv pip install -q huggingface_hub
  ( $E/dl/bin/python - <<'P'
from huggingface_hub import snapshot_download
for r in ["google/gemma-4-31B", "google/gemma-4-12B", "google/gemma-4-12B-it", "Kingsoft-LLM/QZhou-Embedding",
          "AnnaWegmann/Style-Embedding"]:
    snapshot_download(r, allow_patterns=["*.json", "*.safetensors", "*.model", "*.txt", "*.py", "tokenizer*", "*.jinja",
                                         "1_Pooling/*", "modules.json"], max_workers=16)
    print("model ok", r, flush=True)
print("MODELS DONE", flush=True)
P
  ) > $L/download.log 2>&1 &
  build() { local n=$1; shift; uv venv -q -p 3.12 $E/$n && VIRTUAL_ENV=$E/$n uv pip install -q --torch-backend=cu130 torch && VIRTUAL_ENV=$E/$n uv pip install -q "$@"; }
  build penpal "transformers>=5.19" sentence-transformers accelerate pandas pyarrow numpy "spacy>=3.8,<3.9" \
    "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" || echo "FAILED penpal"
  build embed "transformers==4.51.1" "sentence-transformers==4.1.0" accelerate pandas pyarrow numpy || echo "FAILED embed"
  $E/penpal/bin/python -c "import torch, transformers, spacy; spacy.load('en_core_web_sm'); print('penpal ok', torch.cuda.device_count(), transformers.__version__)"
  $E/embed/bin/python -c "import torch, transformers; print('embed ok', torch.cuda.is_available(), transformers.__version__)"
  wait; tail -1 $L/download.log; echo SETUP DONE
}

run() {
  P=$E/penpal/bin/python; Q=$E/embed/bin/python
  $P scripts/01_build_units.py > $L/01.log 2>&1 || { echo "FAILED 01"; exit 1; }
  ( export CUDA_VISIBLE_DEVICES=0
    $Q scripts/02_qzhou_embeddings.py > $L/02.log 2>&1 || echo "FAILED 02"
    $P scripts/03_cisr_embeddings.py > $L/03.log 2>&1 || echo "FAILED 03"
    $P scripts/07_wording_score.py > $L/07.log 2>&1 || echo "FAILED 07"
    echo "GPU0 DONE" ) &
  ( export CUDA_VISIBLE_DEVICES=1
    $P scripts/04_gemma_cross_story.py --batch 4 > $L/04.log 2>&1 || echo "FAILED 04"
    $P scripts/05_gemma_novelty.py > $L/05.log 2>&1 || echo "FAILED 05"
    $P scripts/06_gemma_phi.py > $L/06.log 2>&1 || echo "FAILED 06"
    echo "GPU1 DONE" ) &
  wait; echo "PIPELINE DONE"
}

"$@"
