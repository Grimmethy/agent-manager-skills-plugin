"""Checks every skill in skills/ (standard library only: python3 -m unittest discover -s tests).

Each skill moved into the repo must hold no private value (rules.example.toml), use only placeholders config.example.toml defines,
have scripts that parse, and a SKILL.md whose frontmatter name is its folder name. A new or changed skill is judged by this file, so
a branch that only moves skills still runs a test.
"""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import push_check  # noqa: E402
import skill_config  # noqa: E402

SKILLS = ROOT / 'skills'
CLAUDE_MD = ROOT / 'claude-md'


def skill_dirs(root=SKILLS):
    return sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []


def skill_files(root=SKILLS):
    return sorted(p for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts)


def privacy_hits(root=SKILLS, rules_file=ROOT / 'rules.example.toml'):
    rules = push_check.load_rules(str(rules_file))
    hits = []
    for p in skill_files(root):
        rel = str(p.relative_to(root))
        hits += push_check.scan_text(rel, rules, rel)
        data = p.read_bytes()
        if b'\0' not in data:
            hits += push_check.scan_text(data.decode('utf-8', 'replace'), rules, rel)
    return hits


def undefined_placeholders(root=SKILLS, config=ROOT / 'config.example.toml'):
    known = skill_config.load(str(config), {})
    out = []
    for p in skill_files(root):
        if p.suffix == '.md':
            out += [(str(p.relative_to(root)), n) for n in skill_config.used(p.read_text(errors='replace')) if n not in known]
    return out


def unparsable_scripts(root=SKILLS):
    bad = []
    for p in skill_files(root):
        if p.suffix == '.py':
            try:
                ast.parse(p.read_text())
            except SyntaxError as e:
                bad.append((str(p.relative_to(root)), str(e)))
    return bad


NAME = re.compile(r'\A---\n(?:.*\n)*?name:\s*(\S+)\s*\n(?:.*\n)*?---\n')


# Folders under skills/ that hold shared files and are not skills (skills/roles: ROLES.md and validate_roles.py); named here, not guessed.
NOT_SKILLS = {'roles'}


def misnamed_skills(root=SKILLS):
    bad = []
    for d in skill_dirs(root):
        if d.name in NOT_SKILLS:
            continue
        f = d / 'SKILL.md'
        if not f.is_file():
            bad.append((d.name, 'no SKILL.md'))
            continue
        m = NAME.match(f.read_text(errors='replace'))
        if not m or m.group(1) != d.name:
            bad.append((d.name, f'frontmatter name is {m.group(1) if m else "missing"}'))
    return bad


class SkillsTreeTest(unittest.TestCase):
    def test_no_private_values(self):
        self.assertEqual(privacy_hits(), [])

    def test_every_placeholder_is_in_the_example_config(self):
        self.assertEqual(undefined_placeholders(), [])

    def test_every_script_parses(self):
        self.assertEqual(unparsable_scripts(), [])

    def test_every_skill_names_itself(self):
        self.assertEqual(misnamed_skills(), [])


def numbered_steps(skill_md):
    section = skill_md.split('## Steps\n', 1)[1].split('\n## ', 1)[0]
    return [line for line in section.splitlines() if re.match(r'\d+\. ', line)]


class ChatHandlerStepsTest(unittest.TestCase):
    """The handler skill keeps its routing, tuning, retest, deploy and hand-over steps, each with one pointer."""

    def setUp(self):
        self.steps = numbered_steps((SKILLS / 'chat-handler' / 'SKILL.md').read_text())

    def test_the_steps_exist(self):
        for title in ('Route a discussed idea', 'Tell them where each went', 'Tune what he knows',
                      'Know how his page lists work', 'Retest', 'Deploy and busy check', 'Hand a finding to another terminal'):
            self.assertEqual(sum(f'**{title}.**' in s or f'**{title}**' in s for s in self.steps), 1, title)

    def test_each_step_ends_with_one_pointer(self):
        for step in self.steps:
            self.assertRegex(step, r'\[(automated by|stays manual): [^\]]+\]$')


# Frontmatter parser for name, description, parents
FRONTMATTER = re.compile(r'\A---\n(.*?)\n---\n', re.DOTALL)
FM_NAME = re.compile(r'^name:\s*(.+)$', re.MULTILINE)
FM_DESC = re.compile(r'^description:\s*(.+)$', re.MULTILINE)
FM_PARENTS = re.compile(r'^parents:\s*\[([^\]]*)\]', re.MULTILINE)


def parse_skill_frontmatter(skill_path):
    """Parse frontmatter from a SKILL.md file."""
    text = skill_path.read_text(errors='replace')
    m = FRONTMATTER.match(text)
    if not m:
        return {}
    body = m.group(1)
    name_m = FM_NAME.search(body)
    desc_m = FM_DESC.search(body)
    parents_m = FM_PARENTS.search(body)
    result = {}
    if name_m:
        result['name'] = name_m.group(1).strip()
    if desc_m:
        result['description'] = desc_m.group(1).strip()
    if parents_m:
        parents_str = parents_m.group(1)
        result['parents'] = [p.strip().strip("'").strip('"') for p in parents_str.split(',') if p.strip()]
    return result


class GameBuildingSkillTest(unittest.TestCase):
    """The game-building skill must keep its parents, description and core steps."""

    def setUp(self):
        self.skill_path = SKILLS / 'game-building' / 'SKILL.md'
        self.fm = parse_skill_frontmatter(self.skill_path)
        self.text = self.skill_path.read_text(errors='replace')

    def test_frontmatter_name_matches_folder(self):
        self.assertEqual(self.fm.get('name'), 'game-building')

    def test_description_mentions_game_building(self):
        self.assertIn('game', self.fm.get('description', '').lower())
        self.assertIn('build', self.fm.get('description', '').lower())

    def test_parents_include_game_developer(self):
        self.assertIn('game-developer', self.fm.get('parents', []))

    def test_has_phone_size_playtest_step(self):
        self.assertIn('812 by 375', self.text)
        self.assertIn('two fingers', self.text)

    def test_has_publish_step(self):
        self.assertIn('Feature Forge', self.text)

    def test_has_learned_section(self):
        self.assertIn('## Learned', self.text)


class CadDesignSkillTest(unittest.TestCase):
    """The cad-design skill must keep its parents, description and core steps."""

    def setUp(self):
        self.skill_path = SKILLS / 'cad-design' / 'SKILL.md'
        self.fm = parse_skill_frontmatter(self.skill_path)
        self.text = self.skill_path.read_text(errors='replace')

    def test_frontmatter_name_matches_folder(self):
        self.assertEqual(self.fm.get('name'), 'cad-design')

    def test_description_mentions_cad(self):
        self.assertIn('cad', self.fm.get('description', '').lower())

    def test_parents_include_developer(self):
        self.assertIn('Developer', self.fm.get('parents', []))

    def test_has_collision_test_step(self):
        self.assertIn('sweep', self.text)
        self.assertIn('overlaps', self.text)

    def test_has_export_step(self):
        self.assertIn('Export', self.text)
        self.assertIn('check_export', self.text)

    def test_has_learned_section(self):
        self.assertIn('## Learned', self.text)


class GameDeveloperSkillTest(unittest.TestCase):
    """The game-developer skill must keep its parents, description and core sections."""

    def setUp(self):
        self.skill_path = SKILLS / 'game-developer' / 'SKILL.md'
        self.fm = parse_skill_frontmatter(self.skill_path)
        self.text = self.skill_path.read_text(errors='replace')

    def test_frontmatter_name_matches_folder(self):
        self.assertEqual(self.fm.get('name'), 'game-developer')

    def test_description_mentions_game(self):
        self.assertIn('game', self.fm.get('description', '').lower())

    def test_parents_include_ceo(self):
        self.assertIn('ceo', self.fm.get('parents', []))

    def test_has_duties_section(self):
        self.assertIn('## Duties', self.text)

    def test_has_rules_section(self):
        self.assertIn('## Rules', self.text)

    def test_has_film_section(self):
        self.assertIn('## Making a film', self.text)

    def test_has_scripts_section(self):
        self.assertIn('## Scripts', self.text)


class SharedClaudeMdTest(unittest.TestCase):
    def test_claude_md_exists_is_private_free_and_uses_defined_placeholders(self):
        self.assertTrue((CLAUDE_MD / 'CLAUDE.md').is_file())
        self.assertEqual(privacy_hits(CLAUDE_MD), [])
        self.assertEqual(undefined_placeholders(CLAUDE_MD), [])


class CheckersCatchFaultsTest(unittest.TestCase):
    """The four checks above, run on a temporary tree that has one fault of each kind."""

    def setUp(self):
        import shutil
        import tempfile
        self.tmp = Path(tempfile.mkdtemp(prefix='skills-tree-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def skill(self, name, files):
        for rel, text in files.items():
            p = self.tmp / name / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)

    def test_each_fault_is_found(self):
        dot = '.'
        self.skill('good', {'SKILL.md': '---\nname: good\ndescription: x\n---\nuse {REPOS}\n', 'scripts/a.py': 'x = 1\n'})
        self.skill('leaky', {'SKILL.md': '---\nname: leaky\n---\nhost 100' + dot + '80.1.14\n'})
        self.skill('unknown', {'SKILL.md': '---\nname: unknown\n---\nopen {NOT_DEFINED_ANYWHERE}\n'})
        self.skill('broken', {'SKILL.md': '---\nname: broken\n---\n', 'scripts/b.py': 'def (:\n'})
        self.skill('misnamed', {'SKILL.md': '---\nname: other\n---\n'})
        self.skill('bare', {'notes.md': 'x'})
        self.skill('roles', {'ROLES.md': 'x'})
        self.assertEqual([(w, c) for (w, _, c, _) in privacy_hits(self.tmp)], [('leaky/SKILL.md', 'private_ip')])
        self.assertEqual(undefined_placeholders(self.tmp), [('unknown/SKILL.md', 'NOT_DEFINED_ANYWHERE')])
        self.assertEqual([w for (w, _) in unparsable_scripts(self.tmp)], ['broken/scripts/b.py'])
        self.assertEqual(misnamed_skills(self.tmp), [('bare', 'no SKILL.md'), ('misnamed', 'frontmatter name is other')])


if __name__ == '__main__':
    unittest.main()
