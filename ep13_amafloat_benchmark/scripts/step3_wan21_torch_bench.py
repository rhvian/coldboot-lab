import gc
import hashlib
import json
import os
import time
from pathlib import Path

os.environ["HF_HOME"] = r"<HF_CACHE>"

import torch
import amafloat
from diffusers import WanTransformer3DModel

MODEL_DIR = Path(r"<EP13_DIR>\02_assets\models\Wan2.1-1.3B-transformer\transformer")
OUT_JSON = Path(r"<EP13_DIR>\02_assets\bench_results\bench_wan21.json")
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def sha256_tensor(t: torch.Tensor) -> str:
    b = t.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes()
    return hashlib.sha256(b).hexdigest()


def run_pass(mode: str, hidden_states: torch.Tensor, encoder_hidden_states: torch.Tensor, timestep: torch.Tensor):
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()

    t_load0 = time.time()
    model = WanTransformer3DModel.from_pretrained(str(MODEL_DIR), torch_dtype=torch.bfloat16)
    model.eval()
    compress_s = 0.0
    if mode == "amafloat":
        tc0 = time.time()
        amafloat.compress(model)
        compress_s = time.time() - tc0
    model.to("cuda")
    torch.cuda.synchronize()
    load_s = time.time() - t_load0

    weight_vram_mib = torch.cuda.memory_allocated() / (1024 ** 2)
    torch.cuda.reset_peak_memory_stats()

    with torch.no_grad():
        # Warmup 1 step
        out = model(
            hidden_states=hidden_states,
            timestep=timestep,
            encoder_hidden_states=encoder_hidden_states,
            return_dict=False,
        )[0]
        torch.cuda.synchronize()

        # Timed 5 denoising steps
        step_ms = []
        for _ in range(5):
            t0 = time.perf_counter()
            out = model(
                hidden_states=hidden_states,
                timestep=timestep,
                encoder_hidden_states=encoder_hidden_states,
                return_dict=False,
            )[0]
            torch.cuda.synchronize()
            step_ms.append((time.perf_counter() - t0) * 1000.0)

    peak_vram_mib = torch.cuda.max_memory_allocated() / (1024 ** 2)
    out_cpu = out.detach().cpu()
    h = sha256_tensor(out_cpu)

    del model, out
    gc.collect()
    torch.cuda.empty_cache()

    return {
        "mode": mode,
        "load_s": round(load_s, 2),
        "compress_s": round(compress_s, 2),
        "weight_vram_mib": round(weight_vram_mib, 1),
        "peak_vram_mib": round(peak_vram_mib, 1),
        "step_ms_runs": [round(x, 2) for x in step_ms],
        "step_ms_median": round(sorted(step_ms)[len(step_ms) // 2], 2),
        "latent_sha256": h,
    }, out_cpu


def main():
    print("=" * 78, flush=True)
    print("  EP13 AmaFloat v0.4.0 - Step 3: Wan2.1 1.3B (amafloat-torch) Benchmark", flush=True)
    print(f"  GPU: {torch.cuda.get_device_name(0)} | PyTorch: {torch.__version__}", flush=True)
    print("=" * 78, flush=True)

    torch.manual_seed(42)
    # 480x320x17f latent shape for Wan2.1 (spatial /8 -> 40x60, temporal (17-1)/4+1 = 5)
    hidden_states = torch.randn((1, 16, 5, 40, 60), dtype=torch.bfloat16, device="cuda")
    encoder_hidden_states = torch.randn((1, 512, 4096), dtype=torch.bfloat16, device="cuda")
    timestep = torch.tensor([500], dtype=torch.long, device="cuda")

    print("\n>>> [1/2] Running Pure BF16 Wan2.1 1.3B denoiser ...", flush=True)
    res_bf16, out_bf16 = run_pass("bf16", hidden_states, encoder_hidden_states, timestep)
    print(
        f"    BF16     | weights={res_bf16['weight_vram_mib']:.1f} MiB | peak={res_bf16['peak_vram_mib']:.1f} MiB "
        f"| step={res_bf16['step_ms_median']:.1f} ms | sha256={res_bf16['latent_sha256'][:16]}...",
        flush=True,
    )

    print("\n>>> [2/2] Running AmaFloat-compressed Wan2.1 1.3B denoiser ...", flush=True)
    res_amaf, out_amaf = run_pass("amafloat", hidden_states, encoder_hidden_states, timestep)
    print(
        f"    AmaFloat | weights={res_amaf['weight_vram_mib']:.1f} MiB | peak={res_amaf['peak_vram_mib']:.1f} MiB "
        f"| step={res_amaf['step_ms_median']:.1f} ms | sha256={res_amaf['latent_sha256'][:16]}...",
        flush=True,
    )

    bit_exact = bool(torch.equal(out_bf16, out_amaf))
    max_diff = float((out_bf16.float() - out_amaf.float()).abs().max().item())
    vram_saved = round(res_bf16["peak_vram_mib"] - res_amaf["peak_vram_mib"], 1)
    weight_saved = round(res_bf16["weight_vram_mib"] - res_amaf["weight_vram_mib"], 1)
    overhead_pct = round((res_amaf["step_ms_median"] / res_bf16["step_ms_median"] - 1.0) * 100.0, 2)

    summary = {
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "latent_shape": [1, 16, 5, 40, 60],
        "bf16": res_bf16,
        "amafloat": res_amaf,
        "delta": {
            "weight_vram_saved_mib": weight_saved,
            "peak_vram_saved_mib": vram_saved,
            "step_overhead_pct": overhead_pct,
            "bit_exact_latent": bit_exact,
            "max_abs_diff": max_diff,
            "sha256_match": res_bf16["latent_sha256"] == res_amaf["latent_sha256"],
        },
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 78, flush=True)
    print(f"  WEIGHT VRAM SAVED : -{weight_saved:.1f} MiB ({res_bf16['weight_vram_mib']} -> {res_amaf['weight_vram_mib']} MiB)", flush=True)
    print(f"  PEAK VRAM SAVED   : -{vram_saved:.1f} MiB ({res_bf16['peak_vram_mib']} -> {res_amaf['peak_vram_mib']} MiB)", flush=True)
    print(f"  STEP OVERHEAD     : {overhead_pct:+.2f}% ({res_bf16['step_ms_median']} -> {res_amaf['step_ms_median']} ms)", flush=True)
    print(f"  BIT-EXACT LATENT  : {bit_exact} | max_abs_diff={max_diff} | SHA256 match={summary['delta']['sha256_match']}", flush=True)
    print(f"  SAVED -> {OUT_JSON}", flush=True)
    print("=" * 78, flush=True)


if __name__ == "__main__":
    main()
