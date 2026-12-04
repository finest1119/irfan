"""Synthetic animation controls. Run with pytest or Python's unittest runner."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

try:
    from . import anim_lint as lint
    from . import smoothness_qc as qc
except ImportError:
    import anim_lint as lint
    import smoothness_qc as qc


class GatesTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.frames = self.root / "frames"
        self.frames.mkdir()

    def run_gate(self, gate, args, plan=None):
        report = self.root / "result.json"
        if plan is not None:
            path = self.root / "cuts.json"
            path.write_text(json.dumps(plan))
            args = [*args, "--cuts", str(path)]
        with contextlib.redirect_stderr(io.StringIO()):
            status = gate.main([*map(str, args), "--report", str(report)])
        return status, json.loads(report.read_text())

    def sequence(self, jump=None, flash=False):
        for f in range(1, 49):
            t = (f-1) / 47
            progress = 3*t**2 - 2*t**3
            # A soft-edged panel extends across a static backdrop.
            panel = np.clip((progress*96 - np.arange(96)) / 16, 0, 1)
            image = np.full((160, 96), 52, dtype=np.uint8)
            image[75:115] += (panel*90).astype(np.uint8)
            if jump and (f == jump if flash else f >= jump):
                image[22:30, 15:24] = 245
            Image.fromarray(image).save(self.frames / f"frame_{f:04}.png")

    def smooth(self, plan=None, *extra):
        return self.run_gate(qc, [self.frames, "--strip", self.root/"strip.png", *extra], plan)

    def static(self, code, plan=None):
        path = self.root / "builder.py"
        path.write_text(code)
        return self.run_gate(lint, [path], plan)

    def test_eased_progress_passes(self):
        self.sequence()
        status, r = self.smooth({"process_shots":[[1,48,"panel"]],
                                 "process_regions":{"panel":[0,0.45,1,0.75]}})
        self.assertEqual((status, r["flags"], r["frames"]), (0, [], 48))
        self.assertTrue((self.root/"strip.png").is_file())

    def test_regional_single_frame_step(self):
        self.sequence(jump=24)
        status, r = self.smooth()
        self.assertEqual(status, 1)
        self.assertEqual([(h["kind"],h["start"]) for h in r["flags"]], [("POP",24)])
        self.assertLess(r["flags"][0]["global_mad"],r["thresholds"]["floor"])

    def test_single_frame_flash(self):
        self.sequence(jump=24, flash=True)
        status,r = self.smooth()
        self.assertEqual(status, 1)
        self.assertIn(24, [h["start"] for h in r["flags"]])

    def test_allowed_windows_and_tolerance(self):
        self.sequence(jump=24)
        for plan in ({"cuts":[22]}, {"whips":[[23,25]]}, {"occluded":[[26,28]]}):
            with self.subTest(plan=plan):
                status,r = self.smooth(plan)
                self.assertEqual((status,r["flags"]), (0,[]))
                self.assertIn(24, [h["start"] for h in r["suppressed"]])
        self.assertEqual(self.smooth({"cuts":[21]})[0],1)

    def test_dead_process_region_and_exemption(self):
        self.sequence()
        plan = {"process_shots":[[4,43,"upper area"]], "cuts":[24],
                "process_regions":{"upper area":[0,0,1,0.2]}}
        status,r = self.smooth(plan)
        self.assertEqual(status,1)
        self.assertEqual([(h["start"],h["end"]) for h in r["flags"] if h["kind"]=="DEAD"],
                         [(4,21),(27,43)])
        plan["process_shots"] = [[4,14,"upper area"]]
        self.assertEqual(self.smooth(plan)[0],0)
        plan["process_shots"] = [[4,15,"upper area"]]
        self.assertEqual(self.smooth(plan)[0],1)

    def test_steady_camera_translation(self):
        rng = np.random.default_rng(12)
        world = rng.integers(0, 256, size=(256,180), dtype=np.uint8)
        for i in range(30):
            Image.fromarray(world[:,i:i+144]).save(self.frames/f"pan_{i:04}.png")
        status,r = self.smooth()
        self.assertEqual((status,r["flags"]),(0,[]))

    def textured_pan(self, jump=None):
        rng = np.random.default_rng(2)
        world = rng.integers(18, 32, size=(256, 480), dtype=np.uint8)
        world[105:143, 200:222] = rng.integers(140, 240, size=(38, 22))
        for i in range(48):
            t = i / 47
            x = round(329 * t*t * (3-2*t))  # Up to 11 analysis pixels per frame.
            if i == jump:
                world[40:60, 231:250] = 230
            Image.fromarray(world[:,x:x+144]).save(self.frames/f"pan_{i:04}.png")

    def test_eased_camera_pan_past_textured_sign(self):
        self.textured_pan()
        status, report = self.smooth()
        self.assertEqual((status, report["flags"]), (0, []))

    def test_step_in_world_during_textured_pan(self):
        self.textured_pan(jump=23)
        status, report = self.smooth()
        self.assertEqual(status, 1)
        self.assertEqual([(h["kind"], h["start"], h["pattern"]) for h in report["flags"]],
                         [("POP", 23, "step")])

    def test_frame_after_exemption_is_eligible(self):
        self.sequence(jump=24, flash=True)
        status,r = self.smooth({"cuts":[22]})
        self.assertEqual(status,1)
        self.assertEqual([h["start"] for h in r["flags"]], [25])

    def test_missing_frames_fail_input(self):
        self.sequence()
        (self.frames/"frame_0022.png").unlink()
        with self.assertRaisesRegex(ValueError,"missing PNG"):
            qc.numbered_pngs(self.frames)

    def test_static_helper_and_windows(self):
        src = """def reveal(obj, f):
    obj.hide_render = False
    obj.keyframe_insert('hide_render', frame=f)
for i in range(3):
    reveal(mesh, 9 + 10*i)
"""
        status,r = self.static(src, {"cuts":[10], "whips":[[20,22]], "occluded":[[28,32]]})
        self.assertEqual((status,r["allowed"]), (0,3))
        status,r = self.static(src, {"cuts":[10]})
        self.assertEqual([h["frame"] for h in r["findings"] if h["status"]=="FAIL"],[19,29])

    def test_static_unresolved_and_stepped_state(self):
        src = """if scene.frame_current == 31:
    obj.data = variants[i]
obj.hide_set(flag)
obj.scale = (0, 0, 0)
obj.keyframe_insert(data_path="scale", frame=50)
if int(kp.co.x) in (61, 70):
    kp.interpolation = "CONSTANT"
"""
        status,r = self.static(src, {"cuts":[31, 50, 61]})
        self.assertEqual(status,1)
        self.assertEqual(r["unresolved"],1)
        self.assertEqual({(h["kind"],h["frame"]) for h in r["findings"]},
                         {("stepped_state_swap",31),("visibility_toggle",None),("zero_scale",50),
                          ("constant",61),("constant",70)})

    def test_one_frame_scale_from_zero(self):
        src = """obj.scale = (0, 0, 0)
obj.keyframe_insert("scale", frame=12)
obj.scale = (1, 1, 1)
obj.keyframe_insert("scale", frame=13)
"""
        status,r = self.static(src, {"cuts":[10]})
        self.assertEqual(status, 1)
        self.assertEqual([(h["kind"],h["frame"]) for h in r["findings"] if h["status"] == "FAIL"],
                         [("scale_from_zero",13)])

    def test_pop_helper_and_interval_expressions(self):
        src = """def pop(obj,f):
    keyv(obj, 'scale', f, obj.scale*0.001)
for k in range(3):
    show(piece, [(1, 12+7*k)])
pop(door, 26)
"""
        status,r = self.static(src, {"cuts":[1,12,19,26]})
        self.assertEqual((status,r["allowed"]), (0,8))
        self.assertEqual(r["definitions"][0]["helper"],"pop")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required")
    def test_mp4_uses_same_frame_numbers(self):
        self.sequence(jump=24)
        movie = self.root/"test.mp4"
        subprocess.run(["ffmpeg","-loglevel","error","-framerate","30","-i",
                        str(self.frames/"frame_%04d.png"),"-c:v","libx264","-crf","10",
                        "-pix_fmt","yuv420p",str(movie)], check=True)
        status,r = self.run_gate(qc,[movie,"--strip",self.root/"movie.png"])
        self.assertEqual((status,r["frames"]), (1,48))
        self.assertIn(24, [h["start"] for h in r["flags"]])


if __name__ == "__main__":
    unittest.main()
