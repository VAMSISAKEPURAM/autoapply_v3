from typing import Dict, List, Optional, Type, Any
from .base import JobPlatform
from .naukri import NaukriPlatform
from .linkedin import LinkedInPlatform
from .foundit import FounditPlatform
from .indeed import IndeedPlatform
from .instahyre import InstahyrePlatform
from .configurable import (
    CutshortPlatform,
    WellfoundPlatform,
    HimalayasPlatform,
    TuringPlatform,
    UplersPlatform,
)
from ..utils import setup_logger

logger = setup_logger("platforms")

# Registry mapping platform identifiers to adapter classes
PLATFORM_REGISTRY: Dict[str, Type[JobPlatform]] = {
    "naukri": NaukriPlatform,
    "linkedin": LinkedInPlatform,
    "foundit": FounditPlatform,
    "indeed": IndeedPlatform,
    "cutshort": CutshortPlatform,
    "instahyre": InstahyrePlatform,
    "wellfound": WellfoundPlatform,
    "himalayas": HimalayasPlatform,
    "turing": TuringPlatform,
    "uplers": UplersPlatform,
}


def register_platform(name: str, platform_cls: Type[JobPlatform]):
    """Register a new platform adapter."""
    PLATFORM_REGISTRY[name.lower()] = platform_cls


def get_platform(name: str) -> Optional[JobPlatform]:
    """Retrieve an instantiated platform adapter by name."""
    cls = PLATFORM_REGISTRY.get(name.lower())
    if cls:
        return cls()
    return None


def get_enabled_platforms(
    settings: Dict[str, Any], 
    requested_sites: Optional[List[str]] = None
) -> List[JobPlatform]:
    """
    Get list of active platform adapters based on settings configuration, connected sessions, or CLI overrides.
    Supported sites: naukri, linkedin, indeed, shine, foundit, instahyre
    """
    if requested_sites:
        site_names = [s.strip().lower() for s in requested_sites if s.strip()]
    else:
        configured_sites = settings.get("sites")
        if configured_sites:
            if isinstance(configured_sites, list):
                site_names = [str(s).strip().lower() for s in configured_sites]
            elif isinstance(configured_sites, str):
                site_names = [s.strip().lower() for s in configured_sites.split(",")]
            else:
                site_names = ["naukri", "linkedin"]
        else:
            # Auto-detect: prioritize platforms with saved login sessions, then include all supported
            try:
                from ..browser_automation.auth import has_platform_session
                from shared.constants import SUPPORTED_PLATFORMS
                connected = [p for p in SUPPORTED_PLATFORMS if has_platform_session(p)]
                site_names = connected if connected else ["naukri", "linkedin"]
            except Exception:
                site_names = ["naukri", "linkedin"]

    adapters: List[JobPlatform] = []
    for name in site_names:
        adapter = get_platform(name)
        if adapter:
            adapters.append(adapter)
        else:
            logger.warning(
                f"Platform '{name}' is listed in config, but adapter is not yet registered. Skipping."
            )

    return adapters


def get_all_registered_platforms() -> Dict[str, JobPlatform]:
    """Return dictionary of all registered platform adapter instances."""
    return {name: cls() for name, cls in PLATFORM_REGISTRY.items()}


def print_platform_status_table():
    """Print status of all registered platforms."""
    from rich.console import Console
    from rich.table import Table
    console = Console()
    table = Table(title="Registered Hiring Platforms")
    table.add_column("Platform Code", style="cyan")
    table.add_column("Display Name", style="white")
    table.add_column("Adapter Class", style="green")
    for name, cls in PLATFORM_REGISTRY.items():
        table.add_row(name, getattr(cls, "display_name", name.capitalize()), cls.__name__)
    console.print(table)
