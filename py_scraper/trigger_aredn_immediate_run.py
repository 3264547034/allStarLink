"""在下次应用启动时触发 AREDN 立即执行一轮快照。"""

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime

import redis.asyncio as redis

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_ROOT = os.path.join(PROJECT_ROOT, "src")
if SRC_ROOT not in sys.path:
    sys.path.insert(0, SRC_ROOT)

from link_scraper.config.settings import Settings


STATE_KEY = "aredn:online_snapshot:state"
CURRENT_BATCH_KEY = "aredn:online_snapshot:current_batch"
RUN_LOCK_KEY = "aredn:online_snapshot:run_lock"
LAST_FAILED_KEY = "aredn:online_snapshot:last_failed_batch"


async def main() -> None:
    parser = argparse.ArgumentParser(description="Trigger AREDN immediate run on next startup")
    parser.add_argument(
        "--status",
        choices=["failed", "running"],
        default="failed",
        help="The resume status to write into Redis.",
    )
    parser.add_argument(
        "--clear-lock",
        action="store_true",
        help="Clear stale AREDN run lock before startup.",
    )
    args = parser.parse_args()

    settings = Settings.load()
    redis_client = redis.Redis(
        host=settings.redis.host,
        port=settings.redis.port,
        password=settings.redis.password,
        db=settings.redis.db,
        decode_responses=True,
    )

    batch_no = datetime.now().strftime("%Y%m%d%H")
    payload = json.dumps(
        {
            "status": args.status,
            "batch_no": batch_no,
            "updated_at": datetime.now().isoformat(),
        },
        ensure_ascii=True,
    )

    try:
        await redis_client.set(STATE_KEY, payload)
        await redis_client.set(CURRENT_BATCH_KEY, batch_no)
        await redis_client.set(LAST_FAILED_KEY, batch_no)

        if args.clear_lock:
            await redis_client.delete(RUN_LOCK_KEY)

        print(f"state_key={STATE_KEY}")
        print(f"payload={payload}")
        print(f"current_batch={batch_no}")
        if args.clear_lock:
            print(f"cleared_lock={RUN_LOCK_KEY}")
    finally:
        await redis_client.close()


if __name__ == "__main__":
    asyncio.run(main())
