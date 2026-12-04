"""Offline integration tests for the RunPod capacity loop and generated worker command."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runpod_bench as bench
import runpod_render as rp


class RenderCommandTests(unittest.TestCase):
    def worker(self, failure_stage, message="Vulkan init failed", engine="eevee", fail_gl=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blender = root / "stub"
            blender.write_text("""#!/bin/bash
stage=frames
backend=auto
if [[ $1 == --gpu-backend ]]; then backend=$2; shift 2; fi
while (( $# )); do
    if [[ $1 == --stage ]]; then stage=$2; fi
    shift
done
echo "$stage $backend" >> calls
if [[ $stage == "$FAIL_STAGE" && ( $backend == auto || $FAIL_GL == yes ) ]]; then
    echo "$FAIL_MESSAGE"
    exit 23
fi
echo 'RUNNER success'
""")
            blender.chmod(0o700)
            args = SimpleNamespace(samples=0, eevee_samples=0, keep_format=False)
            with patch.object(rp, "REMOTE_JOB", tmp):
                command, _ = rp.render_command([(5, 7, engine)], 1, args)
            # The same Bash pipeline and exit markers run locally with a stand-in for Blender.
            result = subprocess.run(["/bin/sh", "-c", command.replace("/opt/blender/blender", "./stub")],
                                    env={"PATH": "/usr/bin:/bin", "FAIL_STAGE": failure_stage,
                                         "FAIL_MESSAGE": message, "FAIL_GL": "yes" if fail_gl else "no"},
                                    capture_output=True, text=True, check=True)
            archives = {p.name: p.read_text().strip() for p in root.glob("*.vulkan-fail.log")}
            return (root / "calls").read_text().splitlines(), archives, result.stdout

    def test_preflight_fallback_persists_for_frames(self):
        calls, logs, stdout = self.worker("preflight")
        self.assertEqual(calls, ["preflight auto", "preflight opengl", "frames opengl"])
        self.assertEqual(logs, {"gpu-0-preflight.vulkan-fail.log": "Vulkan init failed"})
        self.assertIn("[g0] RUNNER frames backend=opengl", stdout)
        self.assertIn("[g0] RUNNER EXIT 0", stdout)

    def test_frame_failure_archived_and_retried(self):
        calls, logs, stdout = self.worker("frames")
        self.assertEqual(calls, ["preflight auto", "frames auto", "frames opengl"])
        self.assertEqual(logs, {"gpu-0-frames.vulkan-fail.log": "Vulkan init failed"})
        self.assertIn("RUNNER EXIT 0", stdout)

    def test_stop_on_other_failure_or_failed_retry(self):
        calls, logs, stdout = self.worker("preflight", "bad scene")
        self.assertEqual((calls, logs), (["preflight auto"], {}))
        self.assertIn("RUNNER EXIT 23", stdout)
        calls, logs, stdout = self.worker("preflight", fail_gl=True)
        self.assertEqual(calls, ["preflight auto", "preflight opengl"])
        self.assertEqual(len(logs), 1)
        self.assertIn("RUNNER EXIT 23", stdout)

    def test_cycles_worker_stays_single_pass(self):
        calls, logs, stdout = self.worker("frames", engine="cycles")
        self.assertEqual((calls, logs), (["frames auto"], {}))
        self.assertIn("RUNNER EXIT 23", stdout)


class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.now = 1000
        self.waits = []
        self.api = Mock()
        self.live = {}
        self.api.pods.side_effect = lambda: list(self.live.values())
        self.api.terminate.side_effect = self.terminate
        self.api.gpu_types.return_value = [
            {"id": gpu, "communityPrice": 1, "securePrice": 1} for gpu in ("A", "B", "C")]
        self.args = SimpleNamespace(max_usd=0.6, pods=1, wanted=["A", "B", "C"], allow_existing=False,
                                    min_cap_minutes=0, retry_every=5, max_wait_min=1, boot_retries=2,
                                    image="test", disk_gb=30, boot_timeout=360, blend_source=("unused", "unused"))
        self.job = rp.Job(self.api, self.args, segments=[(1, 5, "eevee")])
        self.stack.enter_context(patch.object(rp, "ensure_ssh_key", return_value="unused"))
        self.stack.enter_context(patch.object(rp.time, "time", side_effect=lambda: self.now))
        self.stack.enter_context(patch.object(rp.time, "monotonic", side_effect=lambda: self.now))
        self.stack.enter_context(patch.object(rp.STOP, "wait", side_effect=self.wait))
        self.log = self.stack.enter_context(patch.object(rp, "log"))
        self.stack.enter_context(patch.object(rp.urllib.request, "urlopen", side_effect=AssertionError("network")))
        self.stack.enter_context(patch.object(rp, "load_api_key", side_effect=AssertionError("credential access")))

    def wait(self, duration):
        self.waits.append(duration)
        self.now += duration
        return False

    def terminate(self, pod_id):
        self.live.pop(pod_id)
        return {}

    def deploy(self, gpu, image, disk, pubkey, name, cloud, **kwargs):
        self.live[gpu] = {"name": name, "id": gpu, "costPerHr": 1}
        return {"data": {"podFindAndDeployOnDemand": {"id": gpu, "costPerHr": 1}}}

    def test_query_errors_exhaust_wait_on_cloud_schedule(self):
        private = "sensitive detail"
        failures = [urllib.error.URLError(private), TimeoutError(private), ConnectionResetError(private),
                    urllib.error.HTTPError(private, 503, private, {}, None)]
        self.api.pods.side_effect = failures + failures
        self.args.max_wait_min = 32 / 60
        with self.assertRaises(rp.NoCapacity):
            rp.acquire_capacity(self.job)
        rounds = [call.args[0] for call in self.log.call_args_list if " round " in call.args[0]]
        self.assertEqual([line.split("(")[1].split(")")[0] for line in rounds],
                         ["COMMUNITY"] * 3 + ["SECURE", "COMMUNITY", "COMMUNITY", "SECURE"])
        self.assertEqual(self.waits, [5] * 6 + [2])
        self.assertNotIn(private, str(self.log.call_args_list))
        self.api.deploy.assert_not_called()

    def test_http_503_ignores_body_even_if_it_looks_like_capacity(self):
        body = io.BytesIO(b'{"errors":[{"message":"no available GPU, private detail"}]}')
        with patch.object(rp.urllib.request, "urlopen",
                          side_effect=urllib.error.HTTPError("unused", 503, "private", {}, body)):
            with self.assertRaisesRegex(rp.ApiUnavailable, "^HTTP 503$"):
                rp.RunPod("unused").gpu_types()
        self.assertEqual(body.tell(), 0)

    def test_lost_single_reply_terminates_all_partial_allocations(self):
        self.job.gpus_per_pod = 2
        events = []
        def allocate(gpu, image, disk, key, name, cloud, **kwargs):
            events.append((kwargs["gpu_count"], gpu))
            if len(events) == 1:
                return {"errors": [{"message": "no available GPU"}]}
            pod_id = str(len(events))
            result = self.deploy(pod_id, image, disk, key, name, cloud)
            self.now += 1
            if len(events) == 3:
                raise ConnectionResetError("private details")
            return result

        self.args.wanted = ["A"]
        self.api.deploy.side_effect = allocate
        self.assertEqual(rp.acquire_capacity(self.job, fallback=True), [self.job])
        self.assertEqual(events, [(2, "A"), (1, "A"), (1, "A"), (2, "A")])
        self.assertEqual([c.args[0] for c in self.api.terminate.call_args_list], ["2", "3"])
        self.assertEqual(set(self.live), {"4"})
        self.assertEqual(self.waits, [5])
        self.assertAlmostEqual(self.job.spent_prev, 3 / 3600)
        self.job.cleanup()
        self.assertFalse(self.live)

    def test_catalog_error_one_round_only(self):
        self.args.max_wait_min = 0
        self.api.gpu_types.side_effect = TimeoutError()
        with self.assertRaises(rp.NoCapacity):
            rp.acquire_capacity(self.job)
        self.api.deploy.assert_not_called()
        self.assertEqual(self.waits, [])

    def test_unconfirmed_cleanup_blocks_new_rental(self):
        self.api.pods.side_effect = [[], TimeoutError(), TimeoutError(), []]
        self.api.deploy.side_effect = [TimeoutError(), {"data": {"podFindAndDeployOnDemand":
                                                                {"id": "replacement", "costPerHr": 1}}}]
        self.assertEqual(rp.acquire_capacity(self.job), [self.job])
        self.assertEqual(self.waits, [5, 5])
        self.assertEqual(self.api.deploy.call_count, 2)

    def test_bench_boot_replacements_preserve_cloud_and_budget(self):
        self.args.max_wait_min = 10
        self.api.pods.side_effect = [TimeoutError()] * 3 + [[]]
        # The first three empty rounds make this a Secure rental.
        def allocate(*args, **kwargs):
            self.api.pods.side_effect = lambda: list(self.live.values())
            return self.deploy(*args, **kwargs)
        self.api.deploy.side_effect = allocate
        attempts = []
        def boot(job):
            attempts.append((job.cloud, job.gpu_id, job.spent_prev, job.deadline - self.now))
            if job.gpu_id != "C":
                self.now += 60
                raise rp.BootFailed("SSH timed out")

        with patch.object(rp.Job, "wait_ssh", boot), patch.object(bench.signal, "signal"), \
             patch.object(bench.signal, "setitimer"), patch.object(rp, "RunPod", return_value=self.api), \
             patch.object(rp, "load_api_key", return_value="unused"), patch.object(bench, "collect_logs"), \
             patch.object(rp.Job, "prepare_remote", side_effect=ValueError("stop after boot")), \
             tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "stop after boot"):
                bench.paid_run({}, self.args, self.args.wanted, Path(tmp) / "bench-job")
        self.assertEqual([a[:2] for a in attempts], [("SECURE", gpu) for gpu in "ABC"])
        self.assertEqual(self.waits, [5] * 3)
        for i, (_, _, spend, remaining) in enumerate(attempts):
            self.assertAlmostEqual(spend, i * 60 / 3600)
            self.assertAlmostEqual(remaining, self.args.max_usd * 3600 - bench.RESERVE - i * 60)
        self.assertEqual([c.args[0] for c in self.api.terminate.call_args_list], list("ABC"))
        self.assertFalse(self.live)

    def test_boot_retries_exhausted(self):
        self.args.boot_retries = 1
        self.api.deploy.side_effect = self.deploy
        try:
            with self.assertRaises(rp.BootFailed):
                rp.acquire_capacity(self.job, boot=Mock(side_effect=rp.BootFailed("timeout")))
        finally:
            self.job.cleanup()
        self.assertEqual(self.api.deploy.call_count, 2)
        self.assertFalse(self.live)
        self.assertEqual(self.waits, [])

    def test_boot_timeout_requires_both_running_and_working_ssh(self):
        self.args.boot_timeout = 6
        self.job.deadline = self.now + 300
        port = {"privatePort": 22, "publicPort": 1234, "isIpPublic": True, "ip": "unused"}
        with patch.object(self.job, "ssh_quick", return_value=(255, "")) as probe, \
             patch.object(self.job, "nap", side_effect=self.wait):
            for status in ("STARTING", "RUNNING"):
                with self.subTest(status=status):
                    self.api.pod.return_value = {"desiredStatus": status, "runtime": {"ports": [port]}}
                    with self.assertRaises(rp.BootFailed):
                        self.job.wait_ssh()
                    self.assertEqual(probe.call_count, int(status == "RUNNING"))

    def test_dead_pod_can_exhaust_budget_before_replacement(self):
        self.args.max_wait_min = 10
        self.api.deploy.side_effect = self.deploy
        self.job.max_usd = 60 / 3600
        def timeout(job):
            self.now += 60
            raise rp.BootFailed("timeout")

        with self.assertRaises(rp.CostCapReached):
            rp.acquire_capacity(self.job, boot=timeout)
        self.assertEqual(self.api.deploy.call_count, 1)
        self.assertFalse(self.live)
        self.assertAlmostEqual(self.job.spent_prev, self.job.max_usd)

    def test_foreign_pods_still_prevent_deployment(self):
        self.live["foreign"] = {"id": "foreign", "name": "unrelated"}
        with self.assertRaisesRegex(RuntimeError, "account already has pods"):
            rp.acquire_capacity(self.job)
        self.api.deploy.assert_not_called()
        self.api.terminate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
