import streamlit as st
import pandas as pd
from src.dashboard.data import build_project_overview, build_timeline, load_dashboard_data
st.set_page_config(layout="wide")

def show() -> None:
    st.title("Projetos")

    try:
        projects, _, _ = load_dashboard_data()
    except (FileNotFoundError, ValueError) as error:
        st.error(f"Não foi possível carregar os CSVs do dashboard: {error}")
        st.stop()

    project_names = sorted(projects["Projeto"].dropna().unique().tolist())
    if not project_names:
        st.info("Nenhum projeto foi encontrado em consolidado_projetos.csv.")
        return

    with st.container(border=True):
        filtro_coluna, _ = st.columns([2, 1])
        with filtro_coluna:
            selected_project = st.selectbox("Nome do Projeto", project_names, label_visibility="visible")

    projeto_info = projects[projects["Projeto"] == selected_project].iloc[0] if not projects[projects["Projeto"] == selected_project].empty else None

    def get_info(coluna, df_row, default="N/D"):
        if df_row is None or coluna not in df_row or pd.isna(df_row[coluna]):
            return default
        value = df_row[coluna]
        if coluna in {"Abertura Briefing", "Conclusão Briefing", "Prazo Original"} or isinstance(value, pd.Timestamp):
            return pd.to_datetime(value).strftime("%d/%m/%Y")
        return str(value)

    overview = build_project_overview(projects)
    resumo = overview[overview["Projeto"] == selected_project]
    resumo = resumo.iloc[0] if not resumo.empty else None

    c1, c2, c3, c4, c5, c6 = st.columns([0.9, 1.3, 1.1, 1.0, 1.1, 1.0])
    for column, label, value in (
        (c1, "Código", get_info("Código", projeto_info)),
        (c2, "Mercado", get_info("Mercado", projeto_info)),
        (c3, "Marca", get_info("Marca", projeto_info)),
        (c4, "Responsável", get_info("Responsável", projeto_info)),
        (c5, "Status", get_info("Status", resumo)),
        (c6, "Categoria", get_info("Categoria", projeto_info)),
    ):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    st.write("")
    c7, c8, c9, c10, c11, c12 = st.columns([1.3, 1.3, 1.1, 0.8, 1.3, 0.8])
    for column, label, value in (
        (c7, "Abertura Briefing", get_info("Abertura Briefing", projeto_info)),
        (c8, "Conclusão Briefing", get_info("Conclusão Briefing", projeto_info)),
        (c9, "Prazo Original", get_info("Prazo Original", projeto_info)),
        (c10, "Desvio (dias)", get_info("Desvio", resumo, "0")),
        (c11, "Conclusão Prevista", get_info("Término", resumo)),
        (c12, "Progresso", f"{get_info('Progresso (%)', resumo, '0')}%"),
    ):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    st.divider()

    timeline = build_timeline(projects, selected_project)
    if timeline.empty:
        st.info("Não há atividades com datas válidas para este projeto.")
        return

    display_columns = [
        "Atividade",
        "Recursos",
        "Progresso (%)",
        "Duração",
        "Inicio",
        "Termino",
        "Situação"
    ]
    
    if "Duração" not in timeline.columns:
        timeline["Duração"] = (pd.to_datetime(timeline["Termino"]) - pd.to_datetime(timeline["Inicio"])).dt.days

    display = timeline[[col for col in display_columns if col in timeline.columns]].rename(
        columns={
            "Recursos": "Responsável",
            "Progresso (%)": "% Completo",
            "Inicio": "Inicio",
            "Termino": "Fim",
            "Situação": "Status Atividade"
        }
    ).copy()
    
    if "Inicio" in display.columns:
        display["Inicio"] = pd.to_datetime(display["Inicio"]).dt.strftime("%d/%m/%y")
    if "Fim" in display.columns:
        display["Fim"] = pd.to_datetime(display["Fim"]).dt.strftime("%d/%m/%y")
    
    st.dataframe(
        display,
        hide_index=True,
        width="stretch",
        column_config={
            "Atividade": st.column_config.TextColumn("Atividade", width="medium"),
            "Responsável": st.column_config.TextColumn("Responsável", width="medium"),
            "Inicio": st.column_config.TextColumn("Início", width="small"),
            "Fim": st.column_config.TextColumn("Fim", width="small"),
            "Status Atividade": st.column_config.TextColumn("Status Atividade", width="medium"),
            "% Completo": st.column_config.ProgressColumn(
                "% Completo", 
                min_value=0, 
                max_value=100, 
                format="%.0f%%"
            )
        }
    )

if __name__ == "__main__":
    show()