import logging
import sys

from loop import get_event_loop
from workflow.settings.settings import get_workflow_settings
from workflow.workflow import workflow

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    settings = get_workflow_settings()
    report = await workflow(settings)

    print(report)


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
