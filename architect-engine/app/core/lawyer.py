from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union


class ConstitutionLoadError(RuntimeError):
    pass


YamlContainer = Union[Dict[str, Any], List[Any]]


class ConstitutionKeeper:
    def __init__(self, constitution_path: Optional[Union[str, Path]] = None) -> None:
        self._constitution_path = (
            Path(constitution_path)
            if constitution_path is not None
            else Path(__file__).with_name("constitution.yaml")
        )
        self._cache: Optional[Dict[str, Any]] = None

    @property
    def constitution_path(self) -> Path:
        return self._constitution_path

    def load(self, *, force_reload: bool = False) -> Dict[str, Any]:
        if self._cache is not None and not force_reload:
            return self._cache

        try:
            raw = self._constitution_path.read_text(encoding="utf-8")
        except FileNotFoundError as e:
            raise ConstitutionLoadError(
                f"Constitution file not found: {self._constitution_path}"
            ) from e

        try:
            self._cache = self._parse_minimal_yaml(raw)
        except Exception as e:
            raise ConstitutionLoadError(
                f"Failed to parse constitution YAML: {self._constitution_path}"
            ) from e

        return self._cache

    def supreme_role(self) -> str:
        constitution = self.load().get("constitution")
        if not isinstance(constitution, dict):
            return ""

        supreme = constitution.get("supreme_authority")
        if not isinstance(supreme, dict):
            return ""

        role = supreme.get("role")
        return str(role) if role is not None else ""

    def supreme_privileges(self) -> List[str]:
        constitution = self.load().get("constitution")
        if not isinstance(constitution, dict):
            return []

        supreme = constitution.get("supreme_authority")
        if not isinstance(supreme, dict):
            return []

        privileges = supreme.get("privileges")
        if isinstance(privileges, list):
            return [str(p) for p in privileges]
        if privileges is None:
            return []
        return [str(privileges)]

    def is_supreme(self, role: Optional[str]) -> bool:
        if role is None:
            return False
        return role == self.supreme_role()

    def has_privilege(self, role: Optional[str], privilege: str) -> bool:
        if not self.is_supreme(role):
            return False
        privileges = self.supreme_privileges()
        return "ALL" in privileges or privilege in privileges

    def operational_statutes(self) -> Dict[str, str]:
        constitution = self.load().get("constitution")
        if not isinstance(constitution, dict):
            return {}

        statutes = constitution.get("operational_statutes")
        if not isinstance(statutes, dict):
            return {}

        return {str(k): str(v) for k, v in statutes.items()}

    def get_statute(self, code: str) -> Optional[str]:
        return self.operational_statutes().get(str(code))

    def dynasty(self) -> Dict[str, Any]:
        constitution = self.load().get("constitution")
        if not isinstance(constitution, dict):
            return {}

        dynasty = constitution.get("dynasty")
        return dynasty if isinstance(dynasty, dict) else {}

    def prime(self) -> Dict[str, Any]:
        prime = self.dynasty().get("prime")
        return prime if isinstance(prime, dict) else {}

    def council(self) -> List[Dict[str, Any]]:
        council = self.dynasty().get("council")
        if not isinstance(council, list):
            return []
        return [m for m in council if isinstance(m, dict)]

    def is_dynasty_member(self, admin_id: Optional[str]) -> bool:
        if not admin_id:
            return False
        if str(self.prime().get("id") or "") == admin_id:
            return True
        return any(str(m.get("id") or "") == admin_id for m in self.council())

    def _get_admin_details(self, admin_id: str) -> Optional[Dict[str, Any]]:
        prime = self.prime()
        if prime and str(prime.get("id") or "") == admin_id:
            return {"seat": "prime", **prime}

        for member in self.council():
            if str(member.get("id") or "") == admin_id:
                return {"seat": "council", **member}

        return None

    def _get_rank(self, admin_id: str) -> Optional[int]:
        details = self._get_admin_details(admin_id)
        if not details:
            return None
        raw = details.get("rank")
        try:
            return int(str(raw))
        except Exception:
            return None

    def can_veto(self, vetoer_id: str, target_id: str) -> bool:
        vetoer_rank = self._get_rank(vetoer_id)
        target_rank = self._get_rank(target_id)

        if vetoer_rank is None or target_rank is None:
            return False

        return vetoer_rank < target_rank

    def evaluate_conflict(
        self, command_a: Dict[str, Any], command_b: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Resolves clashes between two Supreme Authorities using Ordinal Rank precedence."""

        user_a = str(command_a.get("user_id") or "")
        user_b = str(command_b.get("user_id") or "")

        rank_a = self._get_rank(user_a) if user_a else None
        rank_b = self._get_rank(user_b) if user_b else None

        if rank_a is None and rank_b is None:
            self._escalate_to_prime(command_a, command_b)
            return None

        if rank_a is None:
            return command_b
        if rank_b is None:
            return command_a

        if rank_a < rank_b:
            return command_a
        if rank_b < rank_a:
            return command_b

        self._escalate_to_prime(command_a, command_b)
        return None

    def _escalate_to_prime(self, command_a: Dict[str, Any], command_b: Dict[str, Any]) -> None:
        a_user = command_a.get("user_id")
        b_user = command_b.get("user_id")
        print(
            "CO-REGENCY CONFLICT: Equal-rank Supreme commands detected. Escalating to Prime."
        )
        print(f"A.user_id={a_user}")
        print(f"B.user_id={b_user}")

    @staticmethod
    def _parse_minimal_yaml(text: str) -> Dict[str, Any]:
        lines = text.splitlines()
        root: Dict[str, Any] = {}
        stack: List[Tuple[int, YamlContainer]] = [(-1, root)]

        def next_meaningful_line(index: int) -> Optional[Tuple[int, str]]:
            j = index
            while j < len(lines):
                s = lines[j].lstrip()
                if not s or s.startswith("#"):
                    j += 1
                    continue
                return j, s
            return None

        def parse_scalar(value: str) -> Any:
            v = value.strip()
            if not v:
                return ""

            if v.startswith("[") and v.endswith("]"):
                inner = v[1:-1].strip()
                if not inner:
                    return []
                parts = [p.strip() for p in inner.split(",")]
                return [parse_scalar(p) for p in parts]

            if (v.startswith('"') and v.endswith('"')) or (
                v.startswith("'") and v.endswith("'")
            ):
                return v[1:-1]

            return v

        i = 0
        while i < len(lines):
            raw_line = lines[i]
            stripped = raw_line.lstrip()
            if not stripped or stripped.startswith("#"):
                i += 1
                continue

            indent = len(raw_line) - len(stripped)

            while stack and indent <= stack[-1][0]:
                stack.pop()
            if not stack:
                raise ValueError("Invalid YAML indentation")

            container = stack[-1][1]

            if stripped.startswith("- "):
                if not isinstance(container, list):
                    raise ValueError("List item found outside list")

                item = stripped[2:].strip()
                if item == "":
                    look = next_meaningful_line(i + 1)
                    if look is None:
                        child: YamlContainer = {}
                        container.append(child)
                        i += 1
                        continue

                    next_index, next_stripped = look
                    next_indent = len(lines[next_index]) - len(next_stripped)

                    if next_indent <= indent:
                        child = {}
                        container.append(child)
                        i += 1
                        continue

                    child = [] if next_stripped.startswith("- ") else {}
                    container.append(child)
                    stack.append((indent, child))
                    i += 1
                    continue

                if ":" in item:
                    key_part, rest = item.split(":", 1)
                    key = str(parse_scalar(key_part))
                    rest = rest.strip()

                    obj: Dict[str, Any] = {}
                    if rest == "":
                        look = next_meaningful_line(i + 1)
                        if look is None:
                            obj[key] = {}
                        else:
                            next_index, next_stripped = look
                            next_indent = len(lines[next_index]) - len(next_stripped)
                            if next_indent <= indent:
                                obj[key] = {}
                            else:
                                child = [] if next_stripped.startswith("- ") else {}
                                obj[key] = child

                    else:
                        obj[key] = parse_scalar(rest)

                    container.append(obj)
                    stack.append((indent, obj))
                    i += 1
                    continue

                container.append(parse_scalar(item))
                i += 1
                continue

            if ":" not in stripped:
                raise ValueError("Expected mapping entry")

            key_part, rest = stripped.split(":", 1)
            key = str(parse_scalar(key_part))
            rest = rest.strip()

            if not isinstance(container, dict):
                raise ValueError("Mapping entry found inside list")

            if rest == "":
                look = next_meaningful_line(i + 1)
                if look is None:
                    container[key] = {}
                    i += 1
                    continue

                next_index, next_stripped = look
                next_indent = len(lines[next_index]) - len(next_stripped)

                if next_indent <= indent:
                    container[key] = {}
                    i += 1
                    continue

                child: YamlContainer = [] if next_stripped.startswith("- ") else {}
                container[key] = child
                stack.append((indent, child))
                i += 1
                continue

            container[key] = parse_scalar(rest)
            i += 1

        return root
