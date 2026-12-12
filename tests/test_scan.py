import datetime as dt
import unittest
from scan import parse

class ScannerTests(unittest.TestCase):
    def test_filters_links_and_topics(self):
        raw=b'''<rss><channel>
        <item><title>Crypto airdrop</title><link>https://blog.kraken.com/test</link><pubDate>Sat, 12 Dec 2026 10:00:00 GMT</pubDate></item>
        <item><title>Crypto airdrop</title><link>https://example.com/test</link><pubDate>Sat, 12 Dec 2026 10:00:00 GMT</pubDate></item>
        <item><title>Market news</title><link>https://blog.kraken.com/news</link><pubDate>Sat, 12 Dec 2026 10:00:00 GMT</pubDate></item>
        </channel></rss>'''
        now=dt.datetime(2026,12,12,12,tzinfo=dt.timezone.utc)
        self.assertEqual(len(parse(raw,'Kraken Blog',now)),1)
    def test_empty(self):
        self.assertEqual(parse(b'<rss><channel/></rss>','CoinDesk'),[])
