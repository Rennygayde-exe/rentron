import ast
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from utils import permissions

REPO = Path(__file__).resolve().parents[1]


def perms(administrator=False, manage_guild=False):
    return SimpleNamespace(administrator=administrator, manage_guild=manage_guild)


def member(*role_ids, names=(), **perm_flags):
    roles = [SimpleNamespace(id=rid, name=f"role-{rid}") for rid in role_ids]
    roles += [SimpleNamespace(id=999_000 + i, name=n) for i, n in enumerate(names)]
    return SimpleNamespace(roles=roles, guild_permissions=perms(**perm_flags))


class PermissionTests(unittest.TestCase):
    def test_staff_role_id_grants_staff(self):
        with mock.patch.dict(os.environ, {"STAFF_ROLE_ID": "111"}):
            self.assertTrue(permissions.is_staff(member(111)))
            self.assertFalse(permissions.is_staff(member(222)))

    def test_role_named_staff_is_not_enough(self):
        with mock.patch.dict(os.environ, {"STAFF_ROLE_ID": "111"}):
            self.assertFalse(permissions.is_staff(member(names=("Staff", "Admin"))))
            self.assertFalse(permissions.is_operator(member(names=("S6 Professional",))))

    def test_unset_staff_role_falls_back_to_permissions_only(self):
        with mock.patch.dict(os.environ, {"STAFF_ROLE_ID": "0"}):
            self.assertFalse(permissions.is_staff(member(0)))
            self.assertTrue(permissions.is_staff(member(manage_guild=True)))
            self.assertTrue(permissions.is_staff(member(administrator=True)))

    def test_operator_roles_parse_lists_and_ignore_garbage(self):
        env = {"STAFF_ROLE_ID": "111", "BOT_OPERATOR_ROLE_IDS": "333, 444 bogus"}
        with mock.patch.dict(os.environ, env):
            self.assertTrue(permissions.is_operator(member(444)))
            self.assertTrue(permissions.is_operator(member(111)))
            self.assertFalse(permissions.is_operator(member(555)))
            self.assertFalse(permissions.is_staff(member(444)))

    def test_member_without_roles_or_permissions(self):
        self.assertFalse(permissions.is_staff(SimpleNamespace()))


class NoNameBasedAuthorizationTests(unittest.TestCase):
    """Guard against reintroducing `role.name in ("Staff", ...)` style checks."""

    PRIVILEGED = {"Staff", "Admin", "S6 Professional", "Moderator"}

    def test_no_role_name_comparisons_against_privileged_names(self):
        offenders = []
        for path in [REPO / "bot.py", *sorted((REPO / "commands").glob("*.py"))]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Compare):
                    continue
                left = node.left
                if not (isinstance(left, ast.Attribute) and left.attr == "name"):
                    continue
                for comparator in node.comparators:
                    values = []
                    if isinstance(comparator, ast.Constant):
                        values = [comparator.value]
                    elif isinstance(comparator, (ast.Tuple, ast.List, ast.Set)):
                        values = [e.value for e in comparator.elts if isinstance(e, ast.Constant)]
                    if self.PRIVILEGED & set(values):
                        offenders.append(f"{path.name}:{node.lineno}")
        self.assertEqual(offenders, [])


class RemovedModulesTests(unittest.TestCase):
    def test_dangerous_dormant_modules_are_gone(self):
        for rel in ("commands/ssh.py", "commands/massdata.py", "commands/dblookup.py", "signal_handler.py"):
            self.assertFalse((REPO / rel).exists(), rel)
        self.assertNotIn("commands.ssh", (REPO / "bot.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
