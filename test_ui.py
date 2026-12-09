"""Smoke tests with Streamlit AppTest; not a substitute for browser/manual QA."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

class UITests(unittest.TestCase):
    def test_menus_and_scenarios(self):
        at = AppTest.from_file(str(Path(__file__).parent/'app.py'), default_timeout=60).run()
        self.assertFalse(at.exception)
        menu_locations = {
            '📁 Manajemen Proyek': 0,
            '📝 Data Aktivitas': 0,
            '🔗 Jaringan Proyek': 1,
            '📊 Analisis CPM': 1,
            '🎲 Analisis PERT': 1,
            '📅 Gantt Chart': 2,
            '🔄 Simulasi': 2,
            '📄 Laporan': 2,
        }
        for menu, radio_index in menu_locations.items():
            at.sidebar.radio[radio_index].set_value(menu).run()
            self.assertFalse(at.exception, menu)

        # Uji menu Simulasi & Laporan
        at.sidebar.radio[2].set_value('🔄 Simulasi').run()
        at.button[0].click().run()
        self.assertFalse(at.exception)

        at.sidebar.radio[2].set_value('📄 Laporan').run()
        self.assertFalse(at.exception)

if __name__ == '__main__':
    unittest.main(verbosity=2)