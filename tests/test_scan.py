"""The numbers are only worth sharing if deduplication is right - test it on synthetic logs."""
import json
import os
import tempfile
import unittest
from datetime import date

from claude_wrapped.pricing import load_prices
from claude_wrapped.render import render
from claude_wrapped.scan import scan
from claude_wrapped.stats import build

USAGE = {"input_tokens": 10, "output_tokens": 200, "cache_read_input_tokens": 1000,
         "cache_creation_input_tokens": 100, "cache_creation": {"ephemeral_5m_input_tokens": 0}}


def assistant(uuid, msg_id, ts, block, usage=USAGE, model="claude-opus-5", sid="s1"):
    return {"type": "assistant", "uuid": uuid, "sessionId": sid, "timestamp": ts,
            "cwd": "/home/me/code/my-app",
            "message": {"id": msg_id, "model": model, "content": [block], "usage": usage}}


def user(uuid, ts, text, sid="s1", **extra):
    return {"type": "user", "uuid": uuid, "sessionId": sid, "timestamp": ts,
            "cwd": "/home/me/code/my-app", "message": {"role": "user", "content": text}, **extra}


# one prompt, then ONE assistant message written as three lines (thinking, text, tool_use)
SESSION = [
    user("u1", "2026-05-04T10:00:00Z", "fix the login bug"),
    assistant("a1", "msg_1", "2026-05-04T10:00:05Z", {"type": "thinking", "thinking": "..."}),
    assistant("a2", "msg_1", "2026-05-04T10:00:06Z", {"type": "text", "text": "On it"}),
    assistant("a3", "msg_1", "2026-05-04T10:00:07Z", {"type": "tool_use", "id": "toolu_1", "name": "Edit"}),
    user("u2", "2026-05-04T10:00:08Z", [{"type": "tool_result", "tool_use_id": "toolu_1"}],
         toolUseResult={}),
    user("u3", "2026-05-04T10:00:09Z", "<command-name>/clear</command-name>"),
]


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        proj = os.path.join(self.tmp.name, "projects", "-home-me-code-my-app")
        os.makedirs(proj)
        self.write(os.path.join(proj, "s1.jsonl"), SESSION)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, lines):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(x) for x in lines) + "\n{not json\n")

    def test_one_message_counted_once(self):
        sc = scan(self.tmp.name)
        self.assertEqual(len(sc.messages), 1)
        m = sc.messages[0]
        self.assertEqual(m.tokens["output"], 200)          # not 600
        self.assertEqual(list(m.tools.values()), ["Edit"])
        self.assertEqual(m.project, "my-app")

    def test_only_typed_prompts(self):
        self.assertEqual(len(scan(self.tmp.name).prompts), 1)  # not the tool result nor /clear

    def test_resumed_session_copy_is_not_double_counted(self):
        # a resumed session re-writes the old lines into a new file
        proj = os.path.join(self.tmp.name, "projects", "-home-me-code-my-app")
        self.write(os.path.join(proj, "s2.jsonl"), SESSION)
        sc = scan(self.tmp.name)
        self.assertEqual(len(sc.messages), 1)
        self.assertEqual(len(sc.prompts), 1)
        self.assertEqual(sum(len(m.tools) for m in sc.messages), 1)

    def test_cost_and_report(self):
        s = build(scan(self.tmp.name), load_prices())
        # opus-5: 10*5 + 200*25 + 1000*0.5 + 100*5*2 (1h cache write) = 6550 / 1e6
        self.assertAlmostEqual(s["api_usd"], 0.00655)
        self.assertEqual(s["tool_calls"], 1)
        html = render(s)
        self.assertIn("my-app", html)
        self.assertNotIn("fix the login bug", html)         # message text never reaches the report

    def test_archetype(self):
        from claude_wrapped.archetype import pick_archetype
        base = {"night_share": 0.05, "weekend_share": 0.2, "avg_session_min": 30,
                "tool_calls_per_prompt": 5, "active_days": 12}
        self.assertEqual(pick_archetype(base)[0], "The Builder")
        self.assertEqual(pick_archetype({**base, "tool_calls_per_prompt": 42})[0], "The Delegator")
        # night beats delegation: rarer traits come first
        self.assertEqual(pick_archetype({**base, "tool_calls_per_prompt": 42, "night_share": 0.4})[0],
                         "The Night Owl")

    def test_hide_projects(self):
        html = render(build(scan(self.tmp.name), load_prices(), hide_projects=True))
        self.assertNotIn("my-app", html)

    def test_unknown_model_is_unpriced_not_guessed(self):
        proj = os.path.join(self.tmp.name, "projects", "-home-me-code-my-app")
        self.write(os.path.join(proj, "s3.jsonl"), [
            assistant("b1", "msg_9", "2026-05-05T09:00:00Z", {"type": "text", "text": "hi"},
                      model="claude-opus-5-9", sid="s3")])
        s = build(scan(self.tmp.name), load_prices(), since=date(2026, 5, 5))
        self.assertEqual(s["api_usd"], 0)
        self.assertIn("claude-opus-5-9", s["unpriced"])

    def test_fable_5_2_sonnet_5_5_and_haiku_5_5_pricing(self):
        proj = os.path.join(self.tmp.name, "projects", "-home-me-code-my-app")
        long_usage = {"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 100_000,
                      "cache_creation_input_tokens": 100, "cache_creation": {"ephemeral_5m_input_tokens": 0}}
        self.write(os.path.join(proj, "s4.jsonl"), [
            assistant("c1", "msg_f52", "2026-12-01T09:00:00Z", {"type": "text", "text": "hi"},
                      model="claude-fable-5-2", sid="s4"),
            assistant("c2", "msg_s55", "2026-12-01T09:01:00Z", {"type": "text", "text": "hi"},
                      model="claude-sonnet-5-5", sid="s4"),
            assistant("c3", "msg_h55_short", "2026-12-01T09:02:00Z", {"type": "text", "text": "hi"},
                      model="claude-haiku-5-5", sid="s4"),
            assistant("c4", "msg_h55_long", "2026-12-01T09:03:00Z", {"type": "text", "text": "hi"},
                      usage=long_usage, model="claude-haiku-5-5-20261101", sid="s4"),
        ])
        s = build(scan(self.tmp.name), load_prices(), since=date(2026, 12, 1))
        self.assertEqual(s["unpriced"], {})
        by_m = {m["model"]: m["usd"] for m in s["models"]}
        # fable-5-2: (10*8 + 200*40 + 1000*0.20 + 100*8*2) / 1e6 = 0.00988
        self.assertAlmostEqual(by_m["claude-fable-5-2"], 0.00988)
        # sonnet-5-5: (10*2 + 200*10 + 1000*0.10 + 100*2*2) / 1e6 = 0.00252
        self.assertAlmostEqual(by_m["claude-sonnet-5-5"], 0.00252)
        # haiku-5-5 <=100K: (10*0.10 + 200*0.50 + 1000*0.01 + 100*0.10*2) / 1e6 = 0.000131
        self.assertAlmostEqual(by_m["claude-haiku-5-5"], 0.000131)
        # haiku-5-5 >100K: (1000*0.50 + 200*2.50 + 100000*0.05 + 100*0.50*2) / 1e6 = 0.0061
        self.assertAlmostEqual(by_m["claude-haiku-5-5-20261101"], 0.0061)

    def test_custom_prices_override_long_context_tier(self):
        from claude_wrapped.pricing import price_for
        table = load_prices()
        # exact 100K boundary stays on standard tier; 100_001 switches to long-context tier
        self.assertEqual(price_for("claude-haiku-5-5", table, 100_000), (0.10, 0.50, 0.01))
        self.assertEqual(price_for("claude-haiku-5-5", table, 100_001), (0.50, 2.50, 0.05))
        # user override via --prices is not clobbered by built-in LONG_CONTEXT
        custom = {**table, "claude-haiku-5-5": (0.20, 1.00, 0.02)}
        self.assertEqual(price_for("claude-haiku-5-5", custom, 150_000), (0.20, 1.00, 0.02))

    def test_every_bar_has_hover_numbers(self):
        html = render(build(scan(self.tmp.name), load_prices()))
        # 24 hours + 7 weekdays + the day-by-day timeline (drawn twice: wide and narrow)
        self.assertGreaterEqual(html.count('<g class="b" data-t='), 24 + 7 + 2)
        self.assertIn('data-t="Monday"', html)
        self.assertIn('class="pdf"', html)

    def test_pdf_without_browser_explains_instead_of_crashing(self):
        from unittest import mock
        from claude_wrapped import pdf
        with mock.patch.object(pdf, "find_browser", return_value=None):
            err = pdf.html_to_pdf(__file__, os.path.join(self.tmp.name, "x.pdf"))
        self.assertIn("Save as PDF", err)

    def test_extra_archetypes_four_tuple_prices_and_share_card_privacy(self):
        from claude_wrapped.archetype import pick_archetype
        base = {"night_share": 0.05, "morning_share": 0.1, "weekend_share": 0.2, "subagent_share": 0.05,
                "avg_session_min": 30, "tool_calls_per_prompt": 5, "longest_streak_days": 4,
                "models_used": 2, "active_days": 12}
        self.assertEqual(pick_archetype({**base, "morning_share": 0.45})[0], "The Early Bird")
        self.assertEqual(pick_archetype({**base, "subagent_share": 0.35})[0], "The Orchestrator")
        self.assertEqual(pick_archetype({**base, "longest_streak_days": 21})[0], "The Streak Keeper")
        self.assertEqual(pick_archetype({**base, "models_used": 6})[0], "The Polyglot")

        p_file = os.path.join(self.tmp.name, "prices.json")
        with open(p_file, "w", encoding="utf-8") as fh:
            json.dump({"claude-opus-5": [5.0, 25.0, 0.5, 7.5]}, fh)
        s_custom = build(scan(self.tmp.name), load_prices(p_file))
        # 10*5 + 200*25 + 1000*0.5 + 100*7.5 = 6300 / 1e6
        self.assertAlmostEqual(s_custom["api_usd"], 0.0063, places=6)

        s = build(scan(self.tmp.name), load_prices())
        self.assertIn("pace", s)
        html = render(s)
        self.assertIn('id="share-modal"', html)
        self.assertIn('class="btn icon theme-btn"', html)
        marker = '<script id="wrapped-data" type="application/json">'
        start = html.index(marker) + len(marker)
        end = html.index("</script>", start)
        payload = json.loads(html[start:end])
        self.assertNotIn("my-app", json.dumps(payload))
        self.assertEqual(payload["brand"], "Claude Code Wrapped")

    def test_unpriced_project_sorts_below_priced_and_shows_tokens(self):
        proj2 = os.path.join(self.tmp.name, "projects", "-home-me-code-unpriced-proj")
        os.makedirs(proj2)
        big_usage = {"input_tokens": 500_000, "output_tokens": 500_000, "cache_read_input_tokens": 0,
                     "cache_creation_input_tokens": 0, "cache_creation": {"ephemeral_5m_input_tokens": 0}}
        msg = assistant("u9", "msg_unp", "2026-05-05T10:00:00Z", {"type": "text", "text": "hi"},
                        usage=big_usage, model="claude-future-99", sid="s9")
        msg["cwd"] = "/home/me/code/unpriced-proj"
        self.write(os.path.join(proj2, "s9.jsonl"), [msg])
        s = build(scan(self.tmp.name), load_prices())
        self.assertEqual(s["projects"][0]["name"], "my-app")
        self.assertEqual(s["projects"][1]["name"], "unpriced-proj")
        html = render(s)
        self.assertIn("1.0M tok", html)
        self.assertIn("1.0M tokens, no price", html)

    def test_month_chart_includes_empty_gap_months(self):
        proj = os.path.join(self.tmp.name, "projects", "-home-me-code-my-app")
        self.write(os.path.join(proj, "s_aug.jsonl"), [
            assistant("m8", "msg_aug", "2026-08-10T10:00:00Z", {"type": "text", "text": "hi"}, sid="s8")
        ])
        html = render(build(scan(self.tmp.name), load_prices()))
        self.assertIn('data-t="June 2026"', html)
        self.assertIn('data-t="July 2026"', html)

    def test_cli_validates_prices_and_creates_output_dir(self):
        from claude_wrapped.cli import main
        bad_prices = os.path.join(self.tmp.name, "bad.json")
        with open(bad_prices, "w", encoding="utf-8") as fh:
            json.dump({"claude-opus-5": [1, 2]}, fh)
        self.assertEqual(main(["--claude-dir", self.tmp.name, "--prices", bad_prices, "--no-open"]), 1)

        out_html = os.path.join(self.tmp.name, "nested", "out.html")
        self.assertEqual(main(["--claude-dir", self.tmp.name, "-o", out_html, "--no-open"]), 0)
        self.assertTrue(os.path.isfile(out_html))


if __name__ == "__main__":
    unittest.main()
