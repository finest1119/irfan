"""EEVEE benchmark worker. Launched by bench_render.py in one Blender process."""

import json
from pathlib import Path
import platform
import sys
import time

import bpy


def report(event, **fields):
    print("BENCH_EVENT " + json.dumps({"event": event, **fields}), flush=True)


def sample_frames(start, end, count):
    if not 1 <= count <= end - start + 1:
        raise ValueError(f"Choose 1 to {end - start + 1} distinct frames")
    if count == 1:
        return [(start + end) // 2]
    return [start + round(i * (end - start) / (count - 1)) for i in range(count)]


def check_device(request, expected_name):
    report("gpu_init")
    import gpu
    if hasattr(gpu, "init"):
        gpu.init()
    report("gpu_query")
    renderer = gpu.platform.renderer_get()
    vendor = gpu.platform.vendor_get()
    backend = gpu.platform.backend_type_get()
    report("device", renderer=renderer, vendor=vendor, backend=backend)
    if not renderer or renderer.upper() in {"UNKNOWN", "NONE"} or backend not in {"METAL", "OPENGL", "VULKAN"}:
        raise ValueError("Blender could not identify its active graphics device")
    if (request == "METAL" or platform.system() == "Darwin") and backend != "METAL":
        raise ValueError(f"Expected Metal. Active backend is {backend}")
    software = any(name in renderer.lower() for name in (
        "llvmpipe", "lavapipe", "softpipe", "swiftshader", "swrast", "software", "microsoft basic render"
    ))
    if request == "CPU" and not software:
        raise ValueError(f"CPU requested. Blender uses {renderer} ({backend})")
    if request != "CPU" and software:
        raise ValueError(f"Active device is the software renderer {renderer}")
    if expected_name and expected_name.casefold() not in renderer.casefold():
        raise ValueError(f"Expected GPU containing {expected_name!r}. Blender uses {renderer}")


def benchmark(options):
    scene = bpy.context.scene
    render = scene.render
    if render.engine not in {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"}:
        raise ValueError(f"Scene uses {render.engine}. Select an EEVEE scene")
    if options["scale_pct"] is not None:
        render.resolution_percentage = options["scale_pct"]
    if options["preflight"]:
        frames, warmup = [scene.frame_start], None
    else:
        frames = sample_frames(scene.frame_start, scene.frame_end, options["frames"])
        # Use a neighbouring, unsampled frame when available to avoid timing a repeated still.
        measured = set(frames)
        warmup = next((f for f in range(scene.frame_start, scene.frame_end + 1) if f not in measured), frames[0])
    report("plan", blender_version=bpy.app.version_string, engine=render.engine,
           scene=scene.name, frame_range=[scene.frame_start, scene.frame_end],
           frames=frames, warmup_frame=warmup, eevee_samples=scene.eevee.taa_render_samples,
           resolution=[render.resolution_x, render.resolution_y], scale_pct=render.resolution_percentage,
           file_format=render.image_settings.file_format)
    if options["device"] in {"OPTIX", "CUDA"}:
        raise ValueError(f"{options['device']} is a Cycles backend. Use --device auto --expect-gpu RTX for EEVEE.")
    if options["dry_run"]:
        return
    if bpy.app.autoexec_fail:
        raise ValueError("Blender blocked scripts or drivers required by this scene")
    check_device(options["device"], options["expect_gpu"])
    out = Path(options["out"])
    for tree in bpy.data.node_groups:
        for node in tree.nodes:
            if node.bl_idname == "CompositorNodeOutputFile":
                node.directory = str(out / "compositor")
    previous = None
    stages = [("frame", f) for f in frames]
    if warmup is not None:
        stages.insert(0, ("warmup", warmup))
    for stage, frame in stages:
        output = out / f"{stage}-{frame}{render.file_extension}"
        render.filepath = str(output)
        start = time.perf_counter()
        scene.frame_set(frame)
        if bpy.ops.render.render(write_still=True) != {"FINISHED"}:
            raise RuntimeError(f"Render cancelled at frame {frame}")
        elapsed = time.perf_counter() - start
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(f"Blender did not save frame {frame}")
        report(stage, frame=frame, seconds=elapsed)
        if previous:
            previous.unlink()
        previous = output


if __name__ == "__main__":
    try:
        benchmark(json.loads(sys.argv[sys.argv.index("--") + 1]))
    except Exception as exc:
        report("error", message=str(exc))
        raise
