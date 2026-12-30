import importlib.util
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / 'skills/cad-design/scripts/cad_kit.py'
spec = importlib.util.spec_from_file_location('cad_kit', SRC)
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


def part(n, x, y, z, w, d, h, **k):
    return dict(n=n, x=x, y=y, z=z, w=w, d=d, h=h, c='#aabbcc', **k)


class CadKit(unittest.TestCase):
    def test_overlap_on_each_axis_and_touching_is_allowed(self):
        a = part('a', 0, 0, 0, 2, 2, 2)
        self.assertEqual(kit.overlaps([a, part('b', 1, 1, 1, 2, 2, 2)]), [('a', 'b')])
        for x, y, z in ((2, 0, 0), (0, 2, 0), (0, 0, 2), (-2, 0, 0)):
            self.assertEqual(kit.overlaps([a, part('b', x, y, z, 2, 2, 2)]), [])

    def test_outside_names_only_the_part_that_leaves(self):
        ps = [part('in', 0, 0, 0, 5, 5, 5), part('high', 0, 0, 1, 5, 5, 5), part('left', -1, 0, 0, 1, 1, 1)]
        self.assertEqual(kit.outside(ps, (0, 0, 0), (5, 5, 5)), ['high', 'left'])

    def test_sweep_finds_a_part_only_the_motion_reaches(self):
        fixed = [part('floor', 0, 0, 0, 10, 10, 1)]
        self.assertEqual(kit.sweep([('parked', (0, 0, 2, 1, 1, 1))], fixed), [])
        self.assertEqual(kit.sweep([('lowered', (0, 0, .5, 1, 1, 2.5))], fixed), [('lowered', 'floor')])

    def test_package_shares_shapes_and_refuses_a_repeated_name(self):
        ps = [part('p1', 0, 0, 0, 1, 1, 9), part('p2', 5, 0, 0, 1, 1, 9), part('hub', 0, 5, 0, 2, 2, 1, k='cyl')]
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(kit.write_package(d, 'rig', ps), 2)
            text = (Path(d) / 'rig.assy').read_text()
            self.assertEqual(text.count('- part: :p1'), 2)
            self.assertIn('[[127.000, 0.000, 0.000]', text)
            with self.assertRaises(kit.Stop):
                kit.write_package(d, 'rig', ps + [ps[0]])


if __name__ == '__main__':
    unittest.main()
