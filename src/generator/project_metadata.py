import csv
from datetime import datetime, timedelta
from pathlib import Path
import random

MASTER_LIST_COLUMNS = (
    'Código',
    'Projeto',
    'Data Abertura',
    'Mercado',
    'Marca',
    'Categoria',
    'Responsável',
    'Conclusão Briefing',
    'Prazo Original',
)
MASTER_LIST_REQUIRED_COLUMNS = ('Código', 'Projeto', 'Data Abertura')
MARKETS = ('Mercado Interno', 'Exportação', 'Food Service (B2B)')
BRANDS = ('Sabor & Vida', 'VitaSnack', 'DoceCampo', 'NaturaMix')
CATEGORIES = ('Biscoitos', 'Snacks', 'Confeitos', 'Saudáveis')
PROJECT_OWNERS = ('Ana Silva', 'Carlos Mendes', 'Mariana Costa')
PROJECT_NAME_PARTS = (
    'Aurora',
    'Horizonte',
    'Ipê',
    'Origem',
    'Essência',
    'Conexão',
    'Raízes',
    'Caminhos',
    'Pioneiro',
    'Inovação',
    'Alvorada',
    'Integração',
    'Expansão',
    'Renovação',
    'Semente',
    'Equilíbrio',
)

def read_master_projects(master_list_path):
    path = Path(master_list_path)
    if not path.is_file():
        return []

    with path.open('r', encoding='utf-8-sig', newline='') as master_file:
        reader = csv.DictReader(master_file)
        missing_columns = set(MASTER_LIST_REQUIRED_COLUMNS) - set(reader.fieldnames or ())
        if missing_columns:
            missing = ', '.join(sorted(missing_columns))
            raise ValueError(
                f'A lista mestre {path} não contém as colunas obrigatórias: {missing}.'
            )
        return list(reader)

def generate_project_name(rng, existing_names):
    available_names = {
        f'Projeto {first} {second}'
        for first in PROJECT_NAME_PARTS
        for second in PROJECT_NAME_PARTS
        if first != second
    } - existing_names
    if not available_names:
        raise ValueError('Não há nomes únicos disponíveis para novos projetos.')
    return rng.choice(sorted(available_names))

def generate_opening_date(source_start, rng):
    """Escolhe uma data em outra semana do ano, preservando o dia da semana do modelo."""
    return source_start + timedelta(weeks=rng.randint(0, 51))

def generate_project_metadata(rng, opening_date, planned_finish, overdue, project_index=0):
    original_deadline = planned_finish
    if overdue:
        original_deadline -= timedelta(days=rng.randint(7, 30))
    briefing_completion = opening_date + timedelta(days=rng.randint(7, 21))
    return {
        'Mercado': MARKETS[project_index % len(MARKETS)],
        'Marca': BRANDS[project_index % len(BRANDS)],
        'Categoria': CATEGORIES[project_index % len(CATEGORIES)],
        'Responsável': PROJECT_OWNERS[project_index % len(PROJECT_OWNERS)],
        'Conclusão Briefing': briefing_completion.date().isoformat(),
        'Prazo Original': original_deadline.date().isoformat(),
    }

def write_master_projects(master_list_path, projects):
    path = Path(master_list_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    extra_columns = {
        column
        for project in projects
        for column in project
        if column not in MASTER_LIST_COLUMNS
    }
    columns = [*MASTER_LIST_COLUMNS, *sorted(extra_columns)]
    with path.open('w', encoding='utf-8-sig', newline='') as master_file:
        writer = csv.DictWriter(master_file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(projects)

def append_master_project(
    master_list_path, project_code, project_name, opening_date, metadata=None
):
    path = Path(master_list_path)
    existing_projects = read_master_projects(path)
    if any(project['Código'] == project_code for project in existing_projects):
        raise ValueError(f'O código {project_code} já existe na lista mestre {path}.')

    existing_projects.append({
        'Código': project_code,
        'Projeto': project_name,
        'Data Abertura': opening_date.date().isoformat(),
        **(metadata or {}),
    })
    write_master_projects(path, existing_projects)

def latest_master_sequence(master_list_path):
    sequence = 0
    for project in read_master_projects(master_list_path):
        code = project['Código']
        if len(code) == 9 and code[:2].isalpha() and code[2] == '-' and code[6:] == '-26':
            try:
                sequence = max(sequence, int(code[3:6]))
            except ValueError:
                continue
    return sequence