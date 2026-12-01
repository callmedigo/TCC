import random
import unittest
from datetime import date, datetime

import pandas as pd

from src.dashboard.data import _prepare_projects, build_project_overview
from src.generator.project_metadata import (
    BRANDS,
    CATEGORIES,
    MARKETS,
    PROJECT_OWNERS,
    generate_project_metadata,
)


class DashboardMetadataTest(unittest.TestCase):
    def test_synthetic_metadata_has_valid_choices_and_overdue_deadline(self):
        opening = datetime(2026, 1, 5)
        planned_finish = datetime(2026, 7, 10)

        metadata = generate_project_metadata(
            random.Random(7), opening, planned_finish, overdue=True
        )

        self.assertIn(metadata["Mercado"], MARKETS)
        self.assertIn(metadata["Marca"], BRANDS)
        self.assertIn(metadata["Categoria"], CATEGORIES)
        self.assertIn(metadata["Responsável"], PROJECT_OWNERS)
        self.assertLess(datetime.fromisoformat(metadata["Prazo Original"]), planned_finish)

    def test_overview_calculates_delay_from_original_deadline(self):
        projects = pd.DataFrame(
            {
                "Projeto": ["Projeto Sabor", "Projeto Sabor"],
                "Atividade": ["Etapa 1", "Etapa 2"],
                "Recursos": ["Marketing", "P&D"],
                "Percentual completo": ["50", "50"],
                "Inicio": ["2026-06-01", "2026-06-02"],
                "Termino": ["2026-07-10", "2026-07-10"],
                "Duracao (dias)": ["10", "10"],
                "Código": ["AB-001-26", "AB-001-26"],
                "Mercado": ["Mercado Interno", "Mercado Interno"],
                "Marca": ["Sabor & Vida", "Sabor & Vida"],
                "Categoria": ["Biscoitos", "Biscoitos"],
                "Responsável": ["Ana Silva", "Ana Silva"],
                "Conclusão Briefing": [
                    "2026-01-20",
                    "2026-01-20",
                ],
                "Prazo Original": ["2026-06-26", "2026-06-26"],
            }
        )

        overview = build_project_overview(
            _prepare_projects(projects), today=date(2026, 7, 20)
        )

        self.assertEqual(overview.loc[0, "Desvio"], 14)
        self.assertEqual(overview.loc[0, "Status"], "Atrasado")


if __name__ == "__main__":
    unittest.main()
