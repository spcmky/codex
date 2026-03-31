"""Allow running eval harness as: python -m codex.eval.runner"""

import asyncio

from codex.eval.runner import main

asyncio.run(main())
