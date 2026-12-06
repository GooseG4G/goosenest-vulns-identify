import unittest

from app.loop import get_event_loop


class EventLoopTests(unittest.TestCase):
    def tearDown(self):
        event_loop = get_event_loop()

        if not event_loop.is_closed():
            event_loop.close()

        get_event_loop.cache_clear()

    def test_event_loop_is_cached(self):
        self.assertIs(get_event_loop(), get_event_loop())


if __name__ == "__main__":
    unittest.main()
