"""Tests for the motion layer's HTML (no browser needed)."""

import unittest

import motion


class MotionHtmlTests(unittest.TestCase):

    def test_state_text(self):
        self.assertIn(">Trip:Budget|1|0<", motion.state_html("Trip:Budget"))
        self.assertIn(">Dashboard|0|3<", motion.state_html("Dashboard", False, 3))

    def test_state_escapes_and_keeps_separator(self):
        html = motion.state_html("<a|b>")
        self.assertIn("&lt;a/b&gt;|1|0", html)

    def test_host_is_stable_and_versioned(self):
        page = motion.host_html()
        self.assertEqual(page, motion.host_html())
        self.assertIn("function vmMotionInstall", page)
        self.assertNotIn("__VERSION__", page)

    def test_loader_escapes_text(self):
        html = motion.loader_html("<b>Thinking</b>")
        self.assertIn("&lt;b&gt;Thinking&lt;/b&gt;", html)
        self.assertIn("vm-loader-orbit", html)


class AnimationSwitchTests(unittest.TestCase):

    def test_off_rule_only_when_switched_off(self):
        import styles
        self.assertNotIn("animation: none !important", styles.build_css("light", True))
        self.assertIn("animation: none !important", styles.build_css("light", False))


if __name__ == "__main__":
    unittest.main()
