import unittest
from datetime import timedelta

from app.integrations.osv.query.models import OsvQueryPackage, OsvQueryRequest
from app.integrations.osv.query.batch.models import OsvBatchQueryRequest
from app.integrations.osv.osv import get_osv_client
from app.integrations.osv.settings import OsvSettings, get_osv_settings


class OsvTests(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        get_osv_client.cache_clear()
        get_osv_settings.cache_clear()

    async def test_client_uses_default_settings(self):
        client = get_osv_client()

        self.assertEqual(str(client.base_url), "https://api.osv.dev/v1/")
        self.assertEqual(client.headers["Accept"], "application/json")
        self.assertNotIn("Authorization", client.headers)

        await client.aclose()

    def test_settings_can_be_overridden(self):
        settings = OsvSettings(
            _env_file=None,
            OSV_BASE_URL="https://example.test/osv",
            OSV_TRANSPORT_TIMEOUT=timedelta(seconds=5),
        )

        self.assertEqual(str(settings.base_url), "https://example.test/osv")
        self.assertEqual(settings.transport_timeout, timedelta(seconds=5))

    def test_batch_query_serialization(self):
        query = OsvBatchQueryRequest(queries=[
            OsvQueryRequest(
                package=OsvQueryPackage(
                    name="curl",
                    ecosystem="Debian:12",
                ),
                version="7.88.1-10+deb12u5",
            ),
        ])

        self.assertEqual(
            query.model_dump(exclude_none=True),
            {
                "queries": [
                    {
                        "package": {
                            "name": "curl",
                            "ecosystem": "Debian:12",
                        },
                        "version": "7.88.1-10+deb12u5",
                    },
                ],
            },
        )


if __name__ == "__main__":
    unittest.main()
