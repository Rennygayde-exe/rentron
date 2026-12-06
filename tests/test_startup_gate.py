import asyncio
import unittest

from utils.startup_gate import StartupGate


class StartupGateTests(unittest.IsolatedAsyncioTestCase):
    async def test_reconnect_does_not_repeat_successful_setup(self):
        calls = []

        async def setup():
            calls.append("setup")

        gate = StartupGate()
        await gate.run_once(setup)
        await gate.run_once(setup)
        self.assertEqual(calls, ["setup"])

    async def test_concurrent_ready_events_do_not_repeat_setup(self):
        calls = []

        async def setup():
            calls.append("setup")
            await asyncio.sleep(0)

        gate = StartupGate()
        await asyncio.gather(gate.run_once(setup), gate.run_once(setup))
        self.assertEqual(calls, ["setup"])

    async def test_failed_setup_is_reported_on_reconnect_without_retrying_partial_setup(self):
        calls = []

        async def setup():
            calls.append("setup")
            raise RuntimeError("command sync failed")

        gate = StartupGate()
        with self.assertRaisesRegex(RuntimeError, "command sync failed"):
            await gate.run_once(setup)
        with self.assertRaisesRegex(RuntimeError, "command sync failed"):
            await gate.run_once(setup)
        self.assertEqual(calls, ["setup"])


if __name__ == "__main__":
    unittest.main()
