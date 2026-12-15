import unittest
from scripts.translate_editions import apply_translations, english_text


class TranslationTests(unittest.TestCase):
    def test_english_detection_and_platform_hint(self):
        self.assertTrue(english_text("The company is building a new AI model."))
        self.assertFalse(english_text("这是中文，原文包含 AI。"))
        self.assertFalse(english_text("La banque centrale publie son rapport.", "fr"))
        self.assertTrue(english_text("OpenAI confirms GPT update", "en-US"))

    def test_only_missing_english_text_is_translated(self):
        social = [{"excerpt":"The team released a new model.", "language":"en"},
                  {"excerpt":"今日要闻", "language":"zh"},
                  {"excerpt":"Existing", "language":"en", "excerpt_zh":"已翻译"}]
        news = [{"title":"The latest update was delayed", "summary":"The team needs one more week."}]
        calls = []
        def translate(texts):
            calls.extend(texts)
            return ["中文译文"] * len(texts)
        self.assertEqual(apply_translations(social, news, translate), 3)
        self.assertEqual(len(calls), 3)
        self.assertEqual(social[0]["excerpt_zh"], "中文译文")
        self.assertNotIn("excerpt_zh", social[1])
        self.assertEqual(social[2]["excerpt_zh"], "已翻译")
        self.assertEqual(news[0]["title_zh"], "中文译文")
        self.assertEqual(news[0]["summary_zh"], "中文译文")
