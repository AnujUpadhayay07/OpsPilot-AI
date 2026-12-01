import asyncio
import logging

from backend.app.monitoring.system_metrics import get_system_metrics
from backend.app.monitoring.metrics_store import save_metrics


logger = logging.getLogger(__name__)


async def collect_metrics_periodically(interval_seconds=30):
    while True:
        try:
            metrics = await asyncio.to_thread(get_system_metrics)
            await asyncio.to_thread(save_metrics, metrics)

            logger.info(
                "System metrics collected and saved successfully."
            )

        except Exception:
            logger.exception("Background metrics collection failed.")

        await asyncio.sleep(interval_seconds)
