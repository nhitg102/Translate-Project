"""Static integration checks for the merged Phase 3 architecture (no Qt required)."""
import ast
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class ProjectLayoutTests(unittest.TestCase):
    def test_image_controller_uses_correct_project_root(self):
        source = ROOT / 'src/ui/image/image_translation_controller.py'
        self.assertTrue(source.is_file())
        text = source.read_text(encoding='utf-8')
        self.assertIn('parents[3]', text)
        self.assertIn('translation_completed = Signal(', text)

    def test_document_in_panel_and_backend(self):
        controller = ROOT / 'src/ui/document/document_translation_controller.py'
        backend = ROOT / 'src/document/document_translation_service.py'
        main = ROOT / 'src/ui/shell/main_window.py'
        self.assertTrue(controller.is_file())
        self.assertTrue(backend.is_file())
        source = controller.read_text(encoding='utf-8')
        self.assertIn('DocumentTranslationService', source)
        self.assertIn('self.save_button.clicked.connect(self.save_document)', source)
        self.assertNotIn('HistoryRepository', source)
        content = main.read_text(encoding='utf-8')
        self.assertIn('from src.ui.document.document_translation_controller import', content)
        self.assertIn('self.document_controller = DocumentTranslationController(', content)
        self.assertIn('"documentModeButton"', content)

    def test_history_and_favorites_are_separate_panels(self):
        content = (ROOT / 'src/ui/shell/main_window.py').read_text(encoding='utf-8')
        self.assertIn('FavoritesPanel', content)
        self.assertIn('favorites_panel=self.favorites', content)
        self.assertIn('self.history_controller.reload_favorites()', content)
        repo = (ROOT / 'src/storage/history_repository.py').read_text(encoding='utf-8')
        self.assertIn('is_deleted', repo)
        self.assertIn('list_favorites', repo)

    def test_ui_widget_names_for_all_modes(self):
        root = ET.parse(ROOT / 'src/ui/forms/translation_panel.ui').getroot()
        names = {x.get('name') for x in root.iter('widget')}
        for name in ('imageChooseButton', 'documentChooseButton',
                     'documentTranslateButton', 'documentSaveButton'):
            self.assertIn(name, names)

    def test_dependency_groups(self):
        for name in ('ui', 'backend', 'ocr', 'screen', 'document', 'vietocr'):
            self.assertTrue((ROOT / 'requirements' / f'{name}.txt').is_file())
        self.assertIn('requirements/document.txt', (ROOT / 'requirements.txt').read_text(encoding='utf-8'))

    def test_imports_target_local_source(self):
        for file in (ROOT / 'src').rglob('*.py'):
            module = ast.parse(file.read_text(encoding='utf-8'), filename=str(file))
            for node in ast.walk(module):
                if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith('src.'):
                    target = ROOT.joinpath(*node.module.split('.'))
                    self.assertTrue(
                        target.with_suffix('.py').is_file() or (target / '__init__.py').is_file(),
                        f'Missing import {node.module} in {file.relative_to(ROOT)}',
                    )

if __name__ == '__main__':
    unittest.main()
