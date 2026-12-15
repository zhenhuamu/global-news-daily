import unittest
from scripts.topics import AI_TECH, CLIMATE, category_for_display, classify_topic
from scripts.build import articles

class TopicTests(unittest.TestCase):
    def test_separates_climate_and_ai(self):
        self.assertEqual(classify_topic("极端暴雨引发洪水", "国际动态"), CLIMATE)
        self.assertEqual(classify_topic("AI 晶片公司推出推理模型", "全球经济"), AI_TECH)
        self.assertEqual(classify_topic("贸易谈判重启", "国际动态"), "全球经济")
        self.assertEqual(classify_topic("中国制造出口", "国际动态"), "全球经济")
        self.assertEqual(classify_topic("人工智能用于全球气候预测", "国际动态"), AI_TECH)
        self.assertEqual(classify_topic("AI PC 销售抬头", "国际动态"), AI_TECH)
    def test_legacy_archive_uses_new_sections_without_mutating_data(self):
        topic="气候与科技"
        item={"category":topic,"title":"新一代 AI 模型亮相","url":"https://example.com/ai","source":"示例","published_at":"2026-12-15T07:00:00+08:00"}
        self.assertEqual(category_for_display(item), AI_TECH)
        html=articles([item], "ai-tech")
        self.assertIn('id="ai-tech"',html)
        self.assertNotIn('id="climate"',html)
        self.assertEqual(html.count("新一代 AI 模型亮相"),2)
        self.assertEqual(item["category"],topic)
