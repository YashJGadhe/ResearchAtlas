"""
Global asyncio semaphores for CPU-bound work.

Prevents runaway memory / CPU when many users hit heavy endpoints
at once (Excel exports, IEEE Word exports, papers Excel exports).
"""

import asyncio

# Max simultaneous Excel / Word exports across the whole process.
# Tune up if you have more cores + RAM; tune down on small VMs.
EXPORT_SEMAPHORE = asyncio.Semaphore(4)