import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from core10 import Bridge, RouteResult, Router, StateStore
from core10.commands import COMMANDS
from core10.plugins import example


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.state = StateStore(self.directory.name)
        self.router = Router(self.state)

    def route(self, raw):
        result = self.router.route(raw)
        self.assertIsInstance(result, RouteResult)
        return result

    def assert_error(self, raw, code):
        result = self.route(raw)
        self.assertFalse(result.ok)
        self.assertEqual(result.payload["code"], code)

    def test_help_command_table(self):
        result = self.route("/help")
        self.assertEqual(result.source, "command")
        self.assertEqual(result.payload["commands"], [
            "/help", "/status", "/new", "/alias", "/shizuku", "/exec"
        ])

    def test_command_table_read_only(self):
        with self.assertRaises(TypeError):
            COMMANDS["/test"] = lambda *_: None

    def test_unknown(self):
        for value in ("hello", "/missing", "", " "):
            with self.subTest(value=value):
                self.assert_error(value, "ERR_UNKNOWN_CMD")

    def test_invalid_input(self):
        self.assert_error(None, "ERR_INVALID_INPUT")
        self.assert_error('/help "', "ERR_INVALID_ARGS")
        self.assert_error("/help extra", "ERR_INVALID_ARGS")

    def test_rules(self):
        for value in ("help", "status", "new"):
            with self.subTest(value=value):
                result = self.route(value)
                self.assertTrue(result.ok)
                self.assertEqual(result.source, "rule")
                self.assertEqual(result.action, value)

    def test_state_survives_reload(self):
        self.assertTrue(self.route("/alias add h /help").ok)
        self.assertEqual(self.route("/new").payload["session"], 2)
        other = Router(StateStore(self.directory.name))
        self.assertEqual(other.route("/h").action, "help")
        status = other.route("/status").payload
        self.assertEqual(status["session"], 2)
        self.assertEqual(status["requests"], 4)
        self.assertEqual(status["aliases"], 1)

    def test_alias_list_remove(self):
        self.assertTrue(self.route("/alias add s /status").ok)
        self.assertEqual(self.route("/alias list").payload, {"aliases": {"s": "/status"}})
        self.assertEqual(self.route("/s").action, "status")
        self.assertTrue(self.route("/alias remove s").ok)
        self.assert_error("/s", "ERR_UNKNOWN_CMD")
        self.assert_error("/alias remove s", "ERR_UNKNOWN_ALIAS")

    def test_alias_cannot_override_command(self):
        self.assert_error("/alias add help /new", "ERR_INVALID_ALIAS")
        self.assert_error("/alias add nested /unknown", "ERR_INVALID_ALIAS")
        self.assert_error("/alias add a /alias", "ERR_INVALID_ALIAS")
        self.assert_error("/alias add BAD /help", "ERR_INVALID_ALIAS")

    def test_plugin(self):
        self.router.load_plugin(example)
        result = self.route("version")
        self.assertEqual(result.source, "plugin")
        self.assertEqual(result.payload, {"version": "10.0"})
        self.assert_error("/version", "ERR_UNKNOWN_CMD")

    def test_plugin_cannot_shadow(self):
        for key in ("/help", "status", ""):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "ERR_PLUGIN_REGISTRATION"):
                    self.router.register(key, lambda: RouteResult(True, "plugin", key))
        self.assertEqual(self.route("status").source, "rule")
        self.assertEqual(self.route("/status").source, "command")

    def test_plugin_registration_rollback(self):
        def register(router):
            router.register("temporary", example.version)
            router.register("help", example.version)
        with self.assertRaisesRegex(ValueError, "ERR_PLUGIN_REGISTRATION"):
            self.router.load_plugin(SimpleNamespace(register=register))
        self.assert_error("temporary", "ERR_UNKNOWN_CMD")

    def test_plugin_bad_result(self):
        self.router.register("bad", lambda: None)
        self.assert_error("bad", "ERR_PLUGIN_RESULT")

    def test_plugin_failure(self):
        def fail():
            raise RuntimeError("internal")
        self.router.register("failure", fail)
        self.assert_error("failure", "ERR_PLUGIN_FAILURE")

    def test_state_schema_rejects_corrupt_json(self):
        self.state.path.write_text("{", encoding="utf-8")
        self.assert_error("/status", "ERR_STATE_SCHEMA")
        self.assertEqual(self.state.path.read_text(encoding="utf-8"), "{")

    def test_state_schema_rejects_wrong_types(self):
        self.state.count_request()
        data = self.state.read()
        data["requests"] = True
        self.state.path.write_text(json.dumps(data), encoding="utf-8")
        self.assert_error("/status", "ERR_STATE_SCHEMA")

    def test_state_schema_rejects_extra_keys(self):
        self.state.count_request()
        data = self.state.read()
        data["extra"] = 1
        self.state.path.write_text(json.dumps(data), encoding="utf-8")
        self.assert_error("/status", "ERR_STATE_SCHEMA")

    def test_shizuku_offline(self):
        self.assert_error("/shizuku pm list packages", "ERR_SHIZUKU_OFFLINE")

    def test_shizuku_permission(self):
        self.router = Router(self.state, Bridge(self.state, "no_permission"))
        self.assert_error("/shizuku dumpsys battery", "ERR_SHIZUKU_PERM")

    def test_shizuku_simulation_labels(self):
        self.router = Router(self.state, Bridge(self.state, "simulated"))
        for label in ("pm list packages", "pm clear", "dumpsys battery", "cmd package"):
            with self.subTest(label=label):
                result = self.route("/shizuku " + label)
                self.assertTrue(result.ok)
                self.assertEqual(result.payload["status"], "simulated")
                self.assertEqual(result.payload["code"], "OK_SIMULATED")

    def test_shizuku_unsupported_label(self):
        self.assert_error("/shizuku unknown", "ERR_CMD_BLOCKED")

    def test_bridge_envelope(self):
        result = self.route("/exec status")
        self.assertEqual(result.source, "aven_bridge")
        self.assertEqual(set(result.as_dict()), {"ok", "source", "action", "payload"})
        self.assertEqual(result.output(), {
            "source": "aven_bridge", "ok": True,
            "code": "OK_SIMULATED", "target": "pc", "status": "idle",
        })

    def test_bridge_invalid_input_envelope(self):
        for value in ('/exec "', '/shizuku "'):
            result = self.route(value)
            self.assertFalse(result.ok)
            self.assertEqual(result.payload["code"], "ERR_CMD_BLOCKED")
            self.assertEqual(set(result.output()), {"source", "ok", "code", "target", "status"})

    def test_bridge_state_error_envelope(self):
        self.state.path.write_text("{", encoding="utf-8")
        for value in ("/exec status", "/shizuku dumpsys battery"):
            result = self.route(value)
            self.assertEqual(result.payload["code"], "ERR_STATE_SCHEMA")
            self.assertEqual(set(result.output()), {"source", "ok", "code", "target", "status"})

    def test_local_queue(self):
        self.assertEqual(self.route("/exec run").payload["status"], "queued")
        self.assertEqual(self.route("/exec run").payload["status"], "queued")
        other = Router(StateStore(self.directory.name))
        self.assertEqual(other.route("/exec status").payload["status"], "queued")
        self.assertEqual(other.route("/exec sync").payload["status"], "simulated")
        self.assertEqual(other.route("/exec status").payload["status"], "idle")
        self.assertEqual(self.state.read()["queue"], {"pending": 0, "completed": 2})
        other.route("/exec sync")
        self.assertEqual(self.state.read()["queue"]["completed"], 2)

    def test_queue_rejects_arbitrary_payload(self):
        self.assert_error("/exec run example", "ERR_CMD_BLOCKED")
        self.assert_error("/exec unknown", "ERR_CMD_BLOCKED")
        self.assertEqual(self.state.read()["queue"], {"pending": 0, "completed": 0})

    def test_cli_json_only(self):
        run = subprocess.run(
            [sys.executable, "-m", "core10", "--state-dir", self.directory.name],
            input="/help\n/exec status\n/missing\n", capture_output=True, text=True,
            cwd=Path(__file__).resolve().parents[1], check=True,
        )
        self.assertEqual(run.stderr, "")
        output = [json.loads(line) for line in run.stdout.splitlines()]
        self.assertEqual(len(output), 3)
        self.assertEqual(output[0]["action"], "help")
        self.assertEqual(set(output[1]), {"source", "ok", "code", "target", "status"})
        self.assertEqual(output[2]["payload"]["code"], "ERR_UNKNOWN_CMD")

    def test_deterministic_sequence(self):
        inputs = ["/help", "status", "/alias add s /status", "/s",
                  "/exec run", "/exec sync", "/new", "/missing"]
        with tempfile.TemporaryDirectory() as directory:
            other = Router(StateStore(directory))
            self.assertEqual(
                [self.route(value).as_dict() for value in inputs],
                [other.route(value).as_dict() for value in inputs],
            )


if __name__ == "__main__":
    unittest.main()
