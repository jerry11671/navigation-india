"""Nexus Package"""

import contextvars

shadow_mode_var: contextvars.ContextVar[bool] = contextvars.ContextVar("shadow_mode", default=False)
