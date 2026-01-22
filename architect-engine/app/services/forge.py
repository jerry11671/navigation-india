from __future__ import annotations

import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from app.core.lawyer import ConstitutionKeeper


class Forge:
    def __init__(self) -> None:
        self.lawyer = ConstitutionKeeper()

    def deploy_supreme_code(self, module_path: str, new_code: str) -> bool:
        """
        The Fast Track. Used ONLY by Admin Level 4.
        Bypasses logic checks. Only runs Syntax/Safety checks.
        """
        print(f"⚡ SUPREME COMMAND: Deploying to {module_path}")

        module = Path(module_path)
        module.parent.mkdir(parents=True, exist_ok=True)

        backup_path = module.with_name(f"{module.name}.bak.{int(time.time())}")
        try:
            if module.exists():
                shutil.copyfile(module, backup_path)
        except FileNotFoundError:
            pass

        temp_file = module.with_name(f"{module.stem}.temp{module.suffix}")
        temp_file.write_text(new_code, encoding="utf-8")

        try:
            self._quality_check(file_path=temp_file, new_code=new_code)
        except Exception as e:
            print(f"❌ DEPLOY ABORTED: Quality Gate Failed. {e}")
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception:
                pass
            return False

        shutil.move(str(temp_file), str(module))
        print("✅ CODE DEPLOYED. Service Hot-Swap Initiated.")
        return True

    def rollback(self, module_path: str) -> bool:
        module = Path(module_path)
        backup = self._latest_backup_for(module)
        if backup is None:
            print(f"⚠️ ROLLBACK FAILED: No backup found for {module_path}")
            return False

        try:
            if module.exists():
                failed_copy = module.with_name(f"{module.name}.failed.{int(time.time())}")
                shutil.copyfile(module, failed_copy)
        except Exception:
            pass

        shutil.copyfile(backup, module)
        print(f"⚠️ ROYAL GUARD INTERVENTION: Rolled back {module_path} -> {backup}")
        return True

    def _quality_check(self, *, file_path: Path, new_code: str) -> None:
        self._syntax_check(file_path=file_path)
        self._security_scan(new_code=new_code)

    def _syntax_check(self, *, file_path: Path) -> None:
        ext = file_path.suffix.lower()

        if ext == ".py":
            subprocess.check_call([sys.executable, "-m", "py_compile", str(file_path)])
            return

        if ext in {".yaml", ".yml"}:
            ConstitutionKeeper._parse_minimal_yaml(file_path.read_text(encoding="utf-8"))
            return

        if ext == ".dart":
            subprocess.check_call(["dart", "format", "--output=none", str(file_path)])
            return

        subprocess.check_call([sys.executable, "-m", "py_compile", str(file_path)])

    def _security_scan(self, *, new_code: str) -> None:
        patterns = [
            r"sk_live_",
            r"sk_test_",
            r"Zoho-oauthtoken\s+[A-Za-z0-9._-]{10,}",
            r"-----BEGIN (?:RSA|EC|OPENSSH) PRIVATE KEY-----",
            r"AKIA[0-9A-Z]{16}",
        ]

        for p in patterns:
            if re.search(p, new_code):
                raise ValueError("Security Violation: Hardcoded secret detected.")

    def _latest_backup_for(self, module: Path) -> Path | None:
        parent = module.parent
        prefix = f"{module.name}.bak."

        backups = [p for p in parent.glob(f"{module.name}.bak.*") if p.is_file()]
        if not backups:
            return None

        def ts(p: Path) -> int:
            try:
                return int(p.name.split(prefix, 1)[1])
            except Exception:
                return 0

        backups.sort(key=ts, reverse=True)
        return backups[0]
