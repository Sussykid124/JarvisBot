import unittest
from controller import DriveGate


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.gate = DriveGate()

    def arm(self):
        self.assertEqual(self.gate.command(0, 0, False), b"s")

    def test_disarmed_start(self):
        self.assertEqual(self.gate.command(0, -1, True), b"s")
        self.assertEqual(self.gate.command(0, -1, False), b"s")
        self.assertEqual(self.gate.command(0, -1, True), b"s")

    def test_directions_and_deadzone(self):
        self.arm()
        for x, y, command in [(0, -1, b"f"), (0, 1, b"b"),
                              (-1, 0, b"l"), (1, 0, b"r"),
                              (0.1, -0.1, b"s")]:
            self.assertEqual(self.gate.command(x, y, True), command)

    def test_release_requires_neutral_before_rearming(self):
        self.arm()
        self.assertEqual(self.gate.command(0, -1, True), b"f")
        self.assertEqual(self.gate.command(0, -1, False), b"s")
        self.assertEqual(self.gate.command(0, -1, True), b"s")
        self.arm()
        self.assertEqual(self.gate.command(0, -1, True), b"f")

    def test_stop_button_and_disconnect(self):
        self.arm()
        self.assertEqual(self.gate.command(1, 0, True, True), b"s")
        self.assertEqual(self.gate.command(1, 0, True), b"s")
        self.arm()
        self.assertEqual(self.gate.command(1, 0, True), b"r")
        self.gate.reset()
        self.assertEqual(self.gate.command(1, 0, True), b"s")


if __name__ == "__main__":
    unittest.main()
