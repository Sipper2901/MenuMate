"""Spørger de rigtige tjenester én gang om dagen, om deres svar stadig kan læses.

    python .github/live.py

Et svar, appen ikke kan læse, er en fejl. En tjeneste, der er nede eller ikke vil svare GitHub, er
kun en advarsel, for det er ikke appen, der skal rettes. Alt prøves tre gange."""

import asyncio
import re
import sys

from live_checks import CHECKS

DOWN = re.compile(
    r"HTTP (403|408|429|5\d\d)|timeout|timed out|connect|disconnect|resolve|vente", re.IGNORECASE
)
TRIES, WAIT = 3, 60


async def look(name: str, check) -> bool:
    for left in reversed(range(TRIES)):
        try:
            print(f"✅ {name}: {await check()}", flush=True)
        except Exception as err:
            text = f"{type(err).__name__}: {err}"[:300]
            down = isinstance(err, OSError) or DOWN.search(text) is not None
            print(f"{name}: {text}", flush=True)
            if left:
                await asyncio.sleep(WAIT)
                continue
            print(f"::{'warning' if down else 'error'}::{name} {'svarer ikke' if down else 'svarer på en ny måde'}: {text}")  # fmt: skip  # noqa: E501
            return down
        return True
    return True


async def main() -> int:
    return 0 if all(await asyncio.gather(*(look(*row) for row in CHECKS.items()))) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
