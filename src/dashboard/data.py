from datetime import date
from pathlib import Path
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = REPO_ROOT / "data" / "processed"

PROJECT_COLUMNS = (
    "Projeto",
    "Atividade",
    "Recursos",
    "Percentual completo",
    "Inicio",
    "Termino",
    "Duracao (dias)",
)
BSC_COLUMNS = ("Projeto", "Month", "MonthlyPercent", "CumulativePercent")
ICPP_COLUMNS = ("Projeto", "Month", "DataReferencia", "PrevistoAcumulado", "RealizadoAcumulado", "DeltaAV", "ICPP", "MesParcial")
IPP_COLUMNS = ("Month", "ProjetosAtivos", "ProjetosConformes", "IPP")
IAP_COLUMNS = ("Setor", "Month", "AtividadesPlanejadas", "AtividadesRealizadas", "IAP")

def _read_csv(filename: str, required_columns: tuple[str, ...]) -> pd.DataFrame:
    path = PROCESSED_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"CSV não encontrado: {path}")

    dataframe = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
    missing_columns = [column for column in required_columns if column not in dataframe.columns]
    if missing_columns:
        raise ValueError(
            f"O arquivo {path} não contém as colunas obrigatórias: "
            f"{', '.join(missing_columns)}."
        )
    return dataframe.dropna(how="all").reset_index(drop=True)

def _normalize_numeric(series: pd.Series) -> pd.Series:
    normalized = (
        series.astype("string")
        .str.replace(r"[^0-9,.\-]", "", regex=True)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(normalized, errors="coerce")

def _prepare_projects(projects: pd.DataFrame) -> pd.DataFrame:
    prepared = projects.copy()
    prepared["Projeto"] = prepared["Projeto"].astype("string").str.strip()
    prepared["Atividade"] = prepared["Atividade"].astype("string").str.strip()
    prepared["Recursos"] = (
        prepared["Recursos"]
        .astype("string")
        .fillna("-")
        .replace("Desconhecido (-65535)", "Não atribuído")
    )
    prepared["Inicio"] = pd.to_datetime(prepared["Inicio"], errors="coerce")
    prepared["Termino"] = pd.to_datetime(prepared["Termino"], errors="coerce")
    for column in ("Abertura Briefing", "Conclusão Briefing", "Prazo Original"):
        if column in prepared.columns:
            prepared[column] = pd.to_datetime(prepared[column], errors="coerce")
    prepared["_percentual"] = _normalize_numeric(prepared["Percentual completo"]).clip(0, 100).fillna(0)
    prepared["_duracao"] = _normalize_numeric(prepared["Duracao (dias)"])
    return prepared

def _prepare_bsc(dataframe: pd.DataFrame) -> pd.DataFrame:
    prepared = dataframe.copy()
    prepared["Projeto"] = prepared["Projeto"].astype("string").str.strip()
    prepared["Month"] = pd.to_datetime(prepared["Month"], errors="coerce").dt.strftime("%Y-%m")
    prepared["MonthlyPercent"] = _normalize_numeric(prepared["MonthlyPercent"])
    prepared["CumulativePercent"] = _normalize_numeric(prepared["CumulativePercent"])
    return prepared.dropna(subset=["Projeto", "Month"]).reset_index(drop=True)

def _merge_master_list(projects: pd.DataFrame) -> pd.DataFrame:
    master_path = PROCESSED_DIR / "lista_mestre_projetos.csv"
    if not master_path.is_file():
        return projects

    master = pd.read_csv(master_path, encoding="utf-8-sig", dtype=str)
    required_columns = ("Código", "Projeto", "Data Abertura")
    missing_columns = [column for column in required_columns if column not in master.columns]
    if missing_columns:
        raise ValueError(
            f"O arquivo {master_path} não contém as colunas obrigatórias: "
            f"{', '.join(missing_columns)}."
        )

    master["Projeto"] = master["Projeto"].astype("string").str.strip()
    master["Abertura Briefing"] = pd.to_datetime(
        master["Data Abertura"], errors="coerce"
    )
    metadata_columns = [
        "Projeto",
        "Código",
        "Abertura Briefing",
        "Mercado",
        "Marca",
        "Categoria",
        "Responsável",
        "Conclusão Briefing",
        "Prazo Original",
    ]
    for column in metadata_columns:
        if column not in master.columns:
            master[column] = pd.NA
    for column in ("Abertura Briefing", "Conclusão Briefing", "Prazo Original"):
        master[column] = pd.to_datetime(master[column], errors="coerce")
    metadata = master[metadata_columns]
    return projects.merge(
        metadata,
        on="Projeto",
        how="left",
        validate="many_to_one",
    )

def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    projects = _prepare_projects(_read_csv("consolidado_projetos.csv", PROJECT_COLUMNS))
    projects = _merge_master_list(projects)
    planned = _prepare_bsc(_read_csv("indicador_bsc_mensal.csv", BSC_COLUMNS))
    actual = _prepare_bsc(_read_csv("indicador_bsc_realizado.csv", BSC_COLUMNS))
    return projects, planned, actual

def load_indicator_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Carrega ICPP, IPP e IAP gerados por src/bsc/bsc_cons.py."""
    icpp = _read_csv("indicador_icpp.csv", ICPP_COLUMNS)
    ipp = _read_csv("indicador_ipp.csv", IPP_COLUMNS)
    iap = _read_csv("indicador_iap.csv", IAP_COLUMNS)
    for column in ("PrevistoAcumulado", "RealizadoAcumulado", "DeltaAV", "ICPP"):
        icpp[column] = _normalize_numeric(icpp[column]).astype("float64")
    icpp["MesParcial"] = icpp["MesParcial"].astype("string").str.lower().eq("true")
    for column in ("ProjetosAtivos", "ProjetosConformes", "IPP"):
        ipp[column] = _normalize_numeric(ipp[column]).astype("float64")
    for column in ("AtividadesPlanejadas", "AtividadesRealizadas", "IAP"):
        iap[column] = _normalize_numeric(iap[column]).astype("float64")
    return icpp, ipp, iap

def _is_project_summary(projects: pd.DataFrame) -> pd.Series:
    return projects["Recursos"].astype("string").str.contains("macro", case=False, na=False)

def build_project_overview(projects: pd.DataFrame, today: date | None = None) -> pd.DataFrame:
    reference_date = today or date.today()
    activities = projects.loc[~_is_project_summary(projects)].copy()
    if activities.empty:
        activities = projects.copy()

    records: list[dict[str, object]] = []
    for project_name, group in activities.groupby("Projeto", sort=True, dropna=True):
        def metadata_value(column: str, default: str = "N/D"):
            if column not in group:
                return default
            value = group[column].iloc[0]
            return default if pd.isna(value) or value == "" else value

        durations = group["_duracao"].clip(lower=0)
        if durations.notna().any() and durations.fillna(0).sum() > 0:
            progress = float(
                (group["_percentual"].fillna(0) * durations.fillna(0)).sum()
                / durations.fillna(0).sum()
            )
        else:
            progress = float(group["_percentual"].mean())

        start = group["Inicio"].min()
        end = group["Termino"].max()
        original_deadline = (
            group["Prazo Original"].iloc[0]
            if "Prazo Original" in group
            else pd.NaT
        )
        delay = (
            (end.normalize() - original_deadline.normalize()).days
            if pd.notna(end) and pd.notna(original_deadline)
            else pd.NA
        )
        if progress >= 100:
            status = "Concluído"
        elif pd.notna(end) and end.date() < reference_date:
            status = "Atrasado"
        elif pd.notna(start) and start.date() > reference_date:
            status = "Não iniciado"
        else:
            status = "Em andamento"

        records.append(
            {
                "Projeto": project_name,
                "Código": group["Código"].iloc[0] if "Código" in group else "-",
                "Abertura Briefing": (
                    group["Abertura Briefing"].iloc[0]
                    if "Abertura Briefing" in group
                    else pd.NaT
                ),
                "Mercado": metadata_value("Mercado"),
                "Marca": metadata_value("Marca"),
                "Responsável": metadata_value("Responsável"),
                "Categoria": metadata_value("Categoria"),
                "Conclusão Briefing": (
                    group["Conclusão Briefing"].iloc[0]
                    if "Conclusão Briefing" in group
                    else pd.NaT
                ),
                "Prazo Original": original_deadline,
                "Desvio": delay,
                "Início": start,
                "Término": end,
                "Atividades": len(group),
                "Progresso (%)": round(progress, 1),
                "Status": status,
            }
        )

    return pd.DataFrame(
        records,
        columns=[
            "Projeto",
            "Código",
            "Abertura Briefing",
            "Mercado",
            "Marca",
            "Responsável",
            "Categoria",
            "Conclusão Briefing",
            "Prazo Original",
            "Desvio",
            "Início",
            "Término",
            "Atividades",
            "Progresso (%)",
            "Status",
        ],
    )

def build_timeline(projects: pd.DataFrame, project_name: str) -> pd.DataFrame:
    activities = projects.loc[
        (projects["Projeto"] == project_name)
        & ~_is_project_summary(projects)
        & projects["Inicio"].notna()
        & projects["Termino"].notna()
        & (projects["Termino"] >= projects["Inicio"])
    ].copy()
    activities["Progresso (%)"] = activities["_percentual"]
    activities["Termino visual"] = activities["Termino"] + pd.to_timedelta(
        activities["Termino"].eq(activities["Inicio"]).astype(int), unit="D"
    )
    activities["Atividade exibida"] = activities["Atividade"]
    if "OutlineNumber" in activities.columns:
        outline = activities["OutlineNumber"].astype("string").str.strip()
        has_outline = outline.notna() & outline.ne("")
        activities.loc[has_outline, "Atividade exibida"] = (
            outline[has_outline] + " · " + activities.loc[has_outline, "Atividade"]
        )
    return activities.sort_values(["Inicio", "Termino", "Atividade"], kind="stable")

def build_upcoming_activities(projects: pd.DataFrame, today: date | None = None) -> pd.DataFrame:
    reference_date = pd.Timestamp(today or date.today())
    activities = projects.loc[
        ~_is_project_summary(projects)
        & projects["Inicio"].notna()
        & projects["Termino"].notna()
        & (projects["Termino"] >= projects["Inicio"])
        & (projects["_percentual"] < 100)
    ].copy()
    activities["Situação"] = activities["Inicio"].apply(
        lambda start: "Em andamento" if start.date() <= reference_date.date() else "Próxima"
    )
    overdue = activities["Termino"].dt.date < reference_date.date()
    activities.loc[overdue, "Situação"] = "Atrasada"
    activities["Progresso (%)"] = activities["_percentual"]
    return activities.sort_values(["Inicio", "Projeto", "Atividade"], kind="stable")

def build_bsc_comparison(planned: pd.DataFrame, actual: pd.DataFrame) -> pd.DataFrame:
    planned_values = planned[
        ["Projeto", "Month", "MonthlyPercent", "CumulativePercent"]
    ].rename(
        columns={
            "MonthlyPercent": "Planejado mensal (%)",
            "CumulativePercent": "Planejado acumulado (%)",
        }
    )
    actual_values = actual[
        ["Projeto", "Month", "MonthlyPercent", "CumulativePercent"]
    ].rename(
        columns={
            "MonthlyPercent": "Realizado mensal (%)",
            "CumulativePercent": "Realizado acumulado (%)",
        }
    )
    comparison = planned_values.merge(
        actual_values,
        on=["Projeto", "Month"],
        how="outer",
        validate="one_to_one",
    )
    comparison["Desvio mensal (p.p.)"] = (
        comparison["Realizado mensal (%)"] - comparison["Planejado mensal (%)"]
    )
    comparison["Desvio acumulado (p.p.)"] = (
        comparison["Realizado acumulado (%)"] - comparison["Planejado acumulado (%)"]
    )
    return comparison.sort_values(["Projeto", "Month"], kind="stable").reset_index(drop=True)