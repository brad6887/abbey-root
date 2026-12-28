#!/usr/bin/python3 -IB
"""Only in the disposable passwd mount. No model client or trial helper."""
import asyncio
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
import dialogue


async def synthetic(body):
    if (root/'stall-dialogue').exists():
        await asyncio.sleep(15)
    if dialogue.decode(body)['messages'][-1]['content'] != 'Synthetic question':
        raise ValueError()
    return 'Synthetic reply'


if __name__ == '__main__':
    try:
        dialogue.require(sys.argv[1:] == ['-c', dialogue.COMMAND])
        dialogue.STATE = Path('/run') / (
            root.name.removesuffix('-code')+'-dialogue')
        asyncio.run(dialogue.main(synthetic))
    except Exception:
        sys.exit(1)
