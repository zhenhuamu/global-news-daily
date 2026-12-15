import unittest
from scripts.summarize import apply, input_rows

class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.issue={"items":[{"title":"新闻标题","url":"https://example.com/a","source":"示例","summary":""},{"title":"第二条","url":"https://example.com/b","source":"示例","summary":""}]}
        self.context={"https://example.com/a":"发布机构公布新的年度观测数据，涉及三个地区。"}
    def test_only_records_with_context_are_sent(self):
        self.assertEqual([r["id"] for r in input_rows(self.issue,self.context)], [1])
    def test_copied_or_unknown_is_rejected(self):
        self.assertEqual(apply(self.issue,self.context,[{"id":1,"summary":self.context["https://example.com/a"]},{"id":2,"summary":"不允许越界"}]),0)
    def test_uses_only_summary(self):
        self.assertEqual(apply(self.issue,self.context,[{"id":1,"summary":"年度观测数据已发布，覆盖三地。","url":"https://example.net"}]),1)
        self.assertEqual(self.issue["items"][0]["url"],"https://example.com/a")
