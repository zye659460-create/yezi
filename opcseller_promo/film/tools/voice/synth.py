"""Synthesize lines with a local CosyVoice 3 model on CPU. The timbre comes from a short prompt recording."""
import argparse, json, os, random, sys, time
R = os.environ["COSYVOICE_REPO"]          # a checkout of github.com/FunAudioLLM/CosyVoice with its submodule
sys.path[:0] = [R, R + "/third_party/Matcha-TTS"]
import numpy as np, torch, torchaudio
from cosyvoice.cli.cosyvoice import AutoModel

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--cues", required=True)
ap.add_argument("--prompt", required=True)          # wav that gives the timbre
ap.add_argument("--prompt_text", default="")        # its transcript, for mode zs
ap.add_argument("--mode", default="xl")             # xl: prosody from the model; zs: prosody follows the prompt; ins: instruction
ap.add_argument("--instruct", default="")
ap.add_argument("--field", default="say")
ap.add_argument("--only", default="")
ap.add_argument("--speed", type=float, default=1.0)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--out", required=True)
ap.add_argument("--tag", default="")
a = ap.parse_args()
PRE = "You are a helpful assistant.<|endofprompt|>"
cues = json.load(open(a.cues, encoding="utf-8"))["cues"]
if a.only:
    cues = [c for c in cues if c["shot"] in set(a.only.split(","))]
t0 = time.time()
model = AutoModel(model_dir=a.model)
print(f"load {time.time()-t0:.1f}s sr={model.sample_rate}", flush=True)
for c in cues:
    for s in (random.seed, np.random.seed, torch.manual_seed):
        s(a.seed)
    text = c.get(a.field) or c["say"]
    t1 = time.time()
    if a.mode == "xl":
        gen = model.inference_cross_lingual(PRE + text, a.prompt, stream=False, speed=a.speed)
    elif a.mode == "zs":
        gen = model.inference_zero_shot(text, PRE + a.prompt_text, a.prompt, stream=False, speed=a.speed)
    else:
        gen = model.inference_instruct2(text, "You are a helpful assistant. " + a.instruct + "<|endofprompt|>", a.prompt, stream=False, speed=a.speed)
    wav = torch.cat([j["tts_speech"] for j in gen], dim=1)
    name = f"{a.out}/cosy{a.tag}_{c['shot']}.wav"
    torchaudio.save(name, wav, model.sample_rate)
    dur = wav.shape[1] / model.sample_rate
    print(f"{c['shot']} dur={dur:.2f}s took={time.time()-t1:.1f}s rtf={(time.time()-t1)/dur:.1f}", flush=True)
