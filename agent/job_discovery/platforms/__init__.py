"""
Re-export from agent.platforms for backward-compatibility.
"""
from agent.platforms import (
    JobPlatform,
    PLATFORM_REGISTRY,
    register_platform,
    get_platform,
    get_enabled_platforms,
    get_all_registered_platforms,
    print_platform_status_table,
    NaukriPlatform,
    LinkedInPlatform,
    FounditPlatform,
    IndeedPlatform,
    ShinePlatform,
    InstahyrePlatform,
)

__all__ = [
    "JobPlatform",
    "PLATFORM_REGISTRY",
    "register_platform",
    "get_platform",
    "get_enabled_platforms",
    "get_all_registered_platforms",
    "print_platform_status_table",
    "NaukriPlatform",
    "LinkedInPlatform",
    "FounditPlatform",
    "IndeedPlatform",
    "ShinePlatform",
    "InstahyrePlatform",
]
