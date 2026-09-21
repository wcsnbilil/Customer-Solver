"""Customer Solver project settings, including existing deployment compatibility."""
import os
from typing import Optional


def project_env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Prefer Customer Solver settings and accept the previous environment prefix."""
    return os.getenv(f"CUSTOMER_SOLVER_{name}", os.getenv(f"ECHOMIND_{name}", default))
