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

    def test_hit_exact_touching_is_not_collision(self):
        """Face-to-face touching must NOT count as hit — catches `<` mutated to `<=`."""
        a = (0, 0, 0, 2, 2, 2)
        self.assertFalse(kit.hit(a, (2, 0, 0, 1, 2, 2)))   # +x face
        self.assertFalse(kit.hit(a, (0, 2, 0, 1, 2, 2)))   # +y face
        self.assertFalse(kit.hit(a, (0, 0, 2, 2, 2, 1)))   # +z face
        self.assertFalse(kit.hit(a, (-1, 0, 0, 1, 2, 2)))  # -x face (gap)

    def test_hit_requires_overlap_on_all_three_axes(self):
        """Overlap on only one axis must NOT count as hit — catches `all` mutated to `any`."""
        a = (0, 0, 0, 2, 0.5, 0.5)   # x∈[0,2], y∈[0,0.5], z∈[0,0.5]
        b = (0, 1, 0, 0.5, 2, 0.5)   # x∈[0,0.5], y∈[1,3], z∈[0,0.5] — y disjoint
        self.assertFalse(kit.hit(a, b))
        b2 = (3, 0, 0, 0.5, 0.5, 2)  # x disjoint
        self.assertFalse(kit.hit(a, b2))

    def test_hit_barely_inside_passes(self):
        """Two boxes that overlap by more than eps on all axes must count — catches `- eps` mutated to `+ eps`."""
        a = (0, 0, 0, 2, 2, 2)
        b = (0.001, 0.001, 0.001, 2, 2, 2)   # shifted slightly inside, overlap > eps
        self.assertTrue(kit.hit(a, b))

    def test_outside_reports_part_outside_on_one_axis_only(self):
        """A part inside on 2 axes but outside on 1 must still be reported — catches `any` mutated to `all`."""
        ps = [part('in', 0, 0, 0, 5, 5, 5),
              part('wide', 0, 0, 0, 6, 1, 1),   # extends past hi[0] only
              part('tall', 0, 0, 0, 1, 1, 6)]    # extends past hi[2] only
        self.assertEqual(set(kit.outside(ps, (0, 0, 0), (5, 5, 5))), {'wide', 'tall'})

    def test_outside_exact_boundary_is_not_outside(self):
        """A part exactly filling the box must NOT be reported outside — catches off-by-one."""
        ps = [part('edge', 0, 0, 0, 5, 5, 5)]
        self.assertEqual(kit.outside(ps, (0, 0, 0), (5, 5, 5)), [])

    def test_sweep_with_zero_moves_returns_empty(self):
        """No moves means no collisions — catches early-return or incomplete iteration."""
        fixed = [part('floor', 0, 0, 0, 10, 10, 1)]
        self.assertEqual(kit.sweep([], fixed), [])

    def test_sweep_with_multiple_moves_finds_each(self):
        """Each move is checked independently — catches incomplete iteration over moves."""
        fixed = [part('obstacle', 0, 0, 0, 1, 1, 1)]
        moves = [('a', (0, 0, 0, 1, 1, 1)), ('b', (5, 5, 5, 1, 1, 1))]
        result = kit.sweep(moves, fixed)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], ('a', 'obstacle'))

    def test_write_package_empty_parts_succeeds(self):
        """Empty parts list should produce a valid package — catches incomplete iteration."""
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(kit.write_package(d, 'rig', []), 0)
            self.assertTrue((Path(d) / 'partcad.yaml').exists())
            self.assertTrue((Path(d) / 'rig.assy').exists())


if __name__ == '__main__':
    unittest.main()
