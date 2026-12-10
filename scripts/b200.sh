#!/usr/bin/env bash
# Run the metrics pipeline (scripts 01-07) end to end on a UCloud node with one to three B200 GPUs.
#   bash scripts/b200.sh setup   environments and model downloads (ephemeral: /home/ucloud)
#   bash scripts/b200.sh plan    01 on CPU, then the cross-story pair counts (no model): check before the GPU run
#   bash scripts/b200.sh run     01 on CPU, then the GPU steps, one chain per GPU (balanced by token count):
#                                three GPUs  0: 02 QZhou -> 03 CISR -> 07 wording -> 05 novelty
#                                            1: 04 grid
#                                            2: 04 natural + validity -> 06 phi
#                                two GPUs    0: 02 -> 03 -> 07 -> 04 natural -> 06;  1: 04 grid + validity -> 05
#                                one GPU     every step in turn
#   bash scripts/b200.sh pron    robustness check, after run (and seats): PRON added to the content-word mask (01 and 08
#                                --mask-pron, then 04 and 10 --mask-pron; outputs *_pron). Two GPUs: 0 grid, 1 natural + validity + seats. To use one
#                                GPU while another is busy: CUDA_VISIBLE_DEVICES=0 bash scripts/b200.sh pron
#   bash scripts/b200.sh seats   RQ1 on model output, after 01 (run or plan): 08 seat units on CPU, then two GPUs:
#                                0: 09 QZhou -> 09 CISR;  1: 10 Gemma.
#                                One GPU (or CUDA_VISIBLE_DEVICES set): in turn. Minutes.
# Environments (as on the VM, lang/grid/setup_grid.sh, 22 Nov 2026):
#   penpal  torch (cu130), transformers >= 5.19, sentence-transformers, spaCy 3.8 + en_core_web_sm  (01, 03-07)
#   embed   transformers == 4.51.1, sentence-transformers == 4.1.0  (02: QZhou is degenerate under transformers 5)
# Logs go to logs/ in the repo root. Gemma batches are cut at 32,768 padded tokens; a batch that runs out of memory
# is halved and retried (src/homog/lm.py), and every scoring step logs its rate and ETA.
set -uo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_CACHE=/home/ucloud/hf_cache HF_HOME=/home/ucloud/hf_home HF_HUB_ENABLE_HF_TRANSFER=0
# HF_HOME moves the login token, so pass it on (unauthenticated downloads are throttled); Xet downloads restart files
T=~/.cache/huggingface/token; [ -f $T ] || T=/work/12420199/hf_token
[ -f $T ] && export HF_TOKEN=$(cat $T)
export HF_HUB_DISABLE_XET=1
# Gemma's 262k-token vocabulary makes the logits large
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
E=/home/ucloud/envs; L=logs; mkdir -p $E $HF_HUB_CACHE $HF_HOME $L

setup() {
  uv venv -q --allow-existing -p 3.12 $E/dl && VIRTUAL_ENV=$E/dl uv pip install -q huggingface_hub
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
  build() { local n=$1; shift; uv venv -q --allow-existing -p 3.12 $E/$n && VIRTUAL_ENV=$E/$n uv pip install -q --torch-backend=cu130 torch && VIRTUAL_ENV=$E/$n uv pip install -q "$@"; }
  build penpal "transformers>=5.19" sentence-transformers accelerate pandas pyarrow numpy "spacy>=3.8,<3.9" \
    "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" || echo "FAILED penpal"
  build embed "transformers==4.51.1" "sentence-transformers==4.1.0" accelerate pandas pyarrow numpy || echo "FAILED embed"
  $E/penpal/bin/python -c "import torch, transformers, spacy; spacy.load('en_core_web_sm'); print('penpal ok', torch.cuda.device_count(), transformers.__version__)"
  $E/embed/bin/python -c "import torch, transformers; print('embed ok', torch.cuda.is_available(), transformers.__version__)"
  wait; tail -1 $L/download.log; echo SETUP DONE
}

plan() {
  P=$E/penpal/bin/python
  $P scripts/01_build_units.py > $L/01.log 2>&1 || { echo "FAILED 01"; exit 1; }
  tail -60 $L/01.log; grep WARNING $L/01.log
  $P scripts/04_gemma_cross_story.py --plan-only
}

run() {
  P=$E/penpal/bin/python; Q=$E/embed/bin/python
  $P scripts/01_build_units.py > $L/01.log 2>&1 || { echo "FAILED 01"; exit 1; }
  grep WARNING $L/01.log
  emb() {
    $Q scripts/02_qzhou_embeddings.py > $L/02.log 2>&1 || echo "FAILED 02"
    $P scripts/03_cisr_embeddings.py > $L/03.log 2>&1 || echo "FAILED 03"
    $P scripts/07_wording_score.py > $L/07.log 2>&1 || echo "FAILED 07"
  }
  x() { $P scripts/04_gemma_cross_story.py --part "$@" > $L/04_$1.log 2>&1 || echo "FAILED 04 $*"; }
  nov() { $P scripts/05_gemma_novelty.py > $L/05.log 2>&1 || echo "FAILED 05"; }
  phi() { $P scripts/06_gemma_phi.py > $L/06.log 2>&1 || echo "FAILED 06"; }
  on() { local g=$1; shift; ( export CUDA_VISIBLE_DEVICES=$g; for s in "$@"; do eval "$s"; done; echo "GPU$g DONE" ) & }
  case "$(nvidia-smi -L | wc -l | tr -d " ")" in
    1) emb; x natural validity; x grid; nov; phi ;;
    2) on 0 emb "x natural" phi; on 1 "x grid validity" nov; wait ;;
    *) on 0 emb nov; on 1 "x grid"; on 2 "x natural validity" phi; wait ;;
  esac
  echo "PIPELINE DONE"
}

pron() {
  P=$E/penpal/bin/python
  $P scripts/01_build_units.py --mask-pron > $L/01_pron.log 2>&1 || { echo "FAILED 01 pron"; exit 1; }
  tail -1 $L/01_pron.log
  x() { $P scripts/04_gemma_cross_story.py --mask-pron --part "$@" > $L/04_pron_$1.log 2>&1 || echo "FAILED 04 pron $*"; }
  st() {                                     # seats, if built (b200.sh seats)
    [ -f data/interim/units/seats.parquet ] || { echo "no seats.parquet: run seats first; seats skipped"; return; }
    $P scripts/08_seat_units.py --mask-pron > $L/08_pron.log 2>&1 || { echo "FAILED 08 pron"; return; }
    $P scripts/10_seat_gemma.py --mask-pron > $L/10_pron.log 2>&1 || echo "FAILED 10 pron"; }
  if [ -n "${CUDA_VISIBLE_DEVICES:-}" ] || [ "$(nvidia-smi -L | wc -l | tr -d " ")" = 1 ]; then
    x natural validity; st; x grid
  else
    ( export CUDA_VISIBLE_DEVICES=0; x grid ) & ( export CUDA_VISIBLE_DEVICES=1; x natural validity; st ) & wait
  fi
  echo "PRON DONE"
}

seats() {
  P=$E/penpal/bin/python; Q=$E/embed/bin/python
  $P scripts/08_seat_units.py > $L/08.log 2>&1 || { echo "FAILED 08"; exit 1; }
  tail -1 $L/08.log; $P scripts/10_seat_gemma.py --plan-only
  emb() { $Q scripts/09_seat_embeddings.py --model qzhou > $L/09_qzhou.log 2>&1 || echo "FAILED 09 qzhou"
          $P scripts/09_seat_embeddings.py --model cisr > $L/09_cisr.log 2>&1 || echo "FAILED 09 cisr"; }
  gem() { $P scripts/10_seat_gemma.py > $L/10.log 2>&1 || echo "FAILED 10"; }
  if [ -n "${CUDA_VISIBLE_DEVICES:-}" ] || [ "$(nvidia-smi -L | wc -l | tr -d " ")" = 1 ]; then
    emb; gem
  else
    ( export CUDA_VISIBLE_DEVICES=0; emb ) & ( export CUDA_VISIBLE_DEVICES=1; gem ) & wait
  fi
  echo "SEATS DONE"
}

"$@"
