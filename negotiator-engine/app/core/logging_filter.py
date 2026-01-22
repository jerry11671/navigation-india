import logging
import math
import re
from typing import Match


class PrivacyFilter(logging.Filter):
    _phone_re = re.compile(r"\b[6-9]\d{9}\b")
    _coord_re = re.compile(
        r"(?P<prefix>(?:lat|lon|lng|latitude|longitude)\s*[:=]\s*)(?P<num>-?\d+(?:\.\d+)?)",
        flags=re.IGNORECASE,
    )
    _coord_json_re = re.compile(
        r"(?P<prefix>[\"'](?:lat|lon|lng|latitude|longitude)[\"']\s*:\s*)(?P<num>-?\d+(?:\.\d+)?)",
        flags=re.IGNORECASE,
    )

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True

        sanitized = self._phone_re.sub("xxx-xxx-xxxx", message)

        def _replace(match: Match[str]) -> str:
            num_str = match.group("num")
            if "." not in num_str:
                return match.group(0)

            _, decimals = num_str.split(".", 1)
            if len(decimals) <= 2:
                return match.group(0)

            try:
                value = float(num_str)
            except Exception:
                return match.group(0)

            truncated = math.trunc(value * 100) / 100
            return f"{match.group('prefix')}{truncated:.2f}"

        sanitized = self._coord_json_re.sub(_replace, sanitized)
        sanitized = self._coord_re.sub(_replace, sanitized)

        record.msg = sanitized
        record.args = ()
        return True
