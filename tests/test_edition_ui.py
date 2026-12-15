from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build import build


class EditionUITests(unittest.TestCase):
    def test_ai_is_default_and_each_category_has_a_local_anchor(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            build(root/'missing', root/'site')
            homepage=(root/'site'/'index.html').read_text()
            self.assertIn('data-default-panel="ai-tech"', homepage)
            self.assertIn('href="#ai-tech" aria-current="location"', homepage)
            for slug in ('ai-tech','world','economy','social-focus'):
                self.assertIn(f'href="#{slug}"', homepage)
                self.assertIn(f'id="{slug}"', homepage)
