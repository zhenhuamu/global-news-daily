import json, tempfile, unittest
from pathlib import Path
from scripts.build import build, safe_url
class SiteTests(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(safe_url('javascript:alert(1)'), '')
        self.assertEqual(safe_url('https://news.example/test?q=a&b=2'), 'https://news.example/test?q=a&b=2')
    def test_archive_and_markup(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'data'; data.mkdir(); dist=Path(tmp)/'site'
            for day in ['2026-12-14','2026-12-15']:
                (data/f'{day}.json').write_text(json.dumps(dict(date=day,updated_at=day+'T07:42:00+08:00',items=[dict(title='<画面>',source='示例',url='https://news.example/test',summary='示例摘要',category='国际动态',published_at=day+'T07:00:00+08:00')]),ensure_ascii=False))
            build(data,dist)
            home=(dist/'world.html').read_text()
            self.assertIn('&lt;画面&gt;',home)
            self.assertNotIn('<画面>',home)
            self.assertIn('07:42 北京时间',home)
            self.assertIn('2026-12-14.html',(dist/'archive'/'index.html').read_text())
            self.assertIn('../assets/style.css',(dist/'archive'/'2026-12-14.html').read_text())
            for page in (dist/'world.html', dist/'archive'/'2026-12-14-world.html'):
                with self.subTest(page=page.name):
                    self.assertIn(
                        '<a class="origin" href="https://news.example/test" target="_blank" rel="noopener noreferrer"',
                        page.read_text(),
                    )
    def test_empty_without_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); build(root/'no-data',root/'site')
            self.assertIn('尚未发布',(root/'site'/'index.html').read_text())
