import json
import unittest
from unittest.mock import Mock, patch
import scraper as s


class Tests(unittest.TestCase):
    def test_scope(self):
        meta, body = map(json.loads, s.query(25).splitlines())
        self.assertEqual(meta["index"], "zameen-production-ads-en")
        self.assertEqual((body["from"], body["size"]), (25, 25))
        self.assertIn("for-rent", str(body))
        self.assertEqual(body["sort"][0], {"createdAt": "desc"})

    def test_cursor(self):
        body = json.loads(s.query(0, [100, "123"]).splitlines()[1])
        self.assertIn({"range": {"createdAt": {"lt": 100}}},
                      body["query"]["bool"]["filter"][-1]["bool"]["should"])

    def test_validation(self):
        p = dict(externalID=123, title=" House  for rent ", purpose="for-rent",
                 location=[dict(slug="/Islamabad-3", name="Islamabad")],
                 category=[dict(slug="Homes"), dict(nameSingular="House")],
                 price="65,000", description="=1+2", area=92.90304)
        df, bad, dup = s.process([{"hits": [{"_source": v} for v in
                          [p, dict(p, externalID="123"), {}, dict(p, purpose="for-sale")]]}])
        self.assertEqual((len(df),bad,dup), (1,2,1))
        self.assertEqual(df.iloc[0]["Description"], "'=1+2")
        self.assertEqual(df.iloc[0]["Property Area (sq ft)"], 1000)

    def test_links(self):
        self.assertFalse(s.link("https://example.org/a-123-111-4", "123"))
        self.assertTrue(s.link("a-123-111-4", "123").endswith("/Property/a-123-111-4.html"))

    def test_api_failure(self):
        session = Mock()
        session.post.return_value.json.return_value = {"responses":[{"error":"unavailable"}]}
        with self.assertRaises(ValueError):
            list(s.fetch(session, s.query(0)))

    @patch("scraper.time.sleep")
    def test_pagination(self, sleep):
        page = {"hits":[{"_id":i, "sort":[99,str(i)]} for i in range(25)]}
        for limit, expected in [(1,1),(None,2)]:
            pages = []
            with patch("scraper.fetch", side_effect=[[page],[{"hits":[]}]] ) as fetch:
                s.collect(None,limit,pages)
                self.assertEqual(fetch.call_count,expected)
                self.assertEqual(len(pages),1)

    @patch("scraper.time.sleep")
    def test_repeat_stop(self, sleep):
        page = {"hits":[{"_id":i,"sort":[99,str(i)]} for i in range(25)]}
        with patch("scraper.fetch",return_value=[page]):
            with self.assertRaises(ValueError):
                s.collect(None,None,[])
