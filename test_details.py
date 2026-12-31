import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import pandas as pd
from openpyxl import load_workbook
import scraper as s
from details import parse_page, link, enrich

URL = "https://www.zameen.com/Property/test-123-111-4.html"
HTML = f"""<link rel="canonical" href="{URL}"><p>Property ID</p><span>123</span>
<h2>Description</h2><p>Sunny apartment<br>with balcony</p>
<h2>Amenities</h2><p>Lift</p>"""


class DetailTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame([{
            "Property ID": "123", "Property URL": URL, "Description": "Sunny apartment",
            "Description Source": "shortDescription", "Detail Status": "unchecked"}])

    def test_direct_url(self):
        self.assertEqual(link(URL + "?track=x", "123"), URL)

    def test_bad_urls(self):
        for value in [URL.replace("123","321"),URL.replace("www","other"),
                      URL.replace("test","%2f"),URL.replace("https","http")]:
            self.assertFalse(link(value, "123"))

    def test_heading(self):
        self.assertEqual(parse_page(HTML,"123"), ("matched","Sunny apartment with balcony",URL))

    def test_wrong_identity(self):
        self.assertFalse(parse_page(HTML, "456")[1])
        self.assertFalse(parse_page(HTML.replace(">123<",">999<"), "123")[1])

    def test_challenge(self):
        self.assertEqual(parse_page("<title>Security check | Zameen</title>", "123")[0],"blocked")

    def test_excerpt(self):
        self.assertFalse(parse_page(HTML.replace("balcony","balcony..."),"123")[1])

    def test_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,"123.html").write_text(HTML)
            enrich(self.df,s.clean,Path(tmp))
            self.assertEqual(self.df.at[0,"Description"], "Sunny apartment with balcony")

    @patch("details.requests.Session")
    def test_stop_restricted(self, session):
        get = session.return_value.__enter__.return_value.get
        get.return_value = Mock(status_code=403)
        df = pd.concat([self.df,self.df],ignore_index=True)
        enrich(df,s.clean)
        self.assertEqual(get.call_count,1)
        self.assertEqual(df.at[0,"Description Source"],"shortDescription")

    @patch("details.requests.Session")
    def test_delivered_html(self, session):
        get = session.return_value.__enter__.return_value.get
        get.return_value = Mock(status_code=200,content=HTML.encode())
        enrich(self.df,s.clean)
        self.assertEqual(self.df.at[0,"Description Source"],"property page")

    def test_export(self):
        p = dict(externalID="123", link=URL, slug="wrong", title="House",
                 price=55000, purpose="for-rent", location=[dict(slug="/Islamabad-3",name="Islamabad")],
                 category=[dict(slug="Homes")])
        with tempfile.TemporaryDirectory() as tmp:
            df = pd.DataFrame([s.row(p)])
            s.export(df, Path(tmp), True)
            book = load_workbook(Path(tmp,"islamabad_rentals_partial.xlsx"))
            self.assertEqual(book.active["M2"].hyperlink.target,URL)
            book.close()
