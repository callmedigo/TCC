import streamlit as st
import pandas as pd
from datetime import date
from html import escape
from src.dashboard.data import build_project_overview, load_dashboard_data
st.set_page_config(layout="wide")

def render_kpi_card(
    titulo: str,
    valor: object,
    bg_color: str = "#1E1E1E",
    text_color: str = "#FFFFFF",
    border_color: str = "rgba(255,255,255,0.12)",
) -> None:
    st.markdown(
        f"""
        <div style="
            background-color: {escape(bg_color, quote=True)};
            color: {escape(text_color, quote=True)};
            border: 1px solid {escape(border_color, quote=True)};
            border-radius: 10px;
            padding: 12px 16px;
            min-height: 88px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        ">
            <div style="font-size: 0.85rem; font-weight: 600; opacity: 0.92;">{escape(str(titulo))}</div>
            <div style="font-size: 1.75rem; font-weight: 700; line-height: 1.1;">{escape(str(valor))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def show() -> None:
    st.title("Lista Mestre")

    try:
        projects, _, _ = load_dashboard_data()
    except (FileNotFoundError, ValueError) as error:
        st.error(f"Não foi possível carregar os CSVs do dashboard: {error}")
        st.stop()

    overview = build_project_overview(projects)
    if overview.empty:
        st.info("Nenhum projeto foi encontrado em consolidado_projetos.csv.")
        return

    for col in ["Mercado", "Marca", "Categoria", "Ano", "Desvio"]:
        if col not in overview.columns:
            overview[col] = "N/D"
    if "Código" not in overview.columns:
        overview["Código"] = "-"
    with st.container(border=True):
        f1, f2, f3, f4, f5, f6, f7 = st.columns(7)

        with f1:
            projetos_lista = ["Todos"] + sorted(overview["Projeto"].dropna().unique().tolist())
            sel_projeto = st.selectbox("Nome Projeto", projetos_lista)
        with f2:
            mercado_lista = ["Todos"] + sorted(overview["Mercado"].astype(str).dropna().unique().tolist())
            sel_mercado = st.selectbox("Mercado", mercado_lista)
        with f3:
            marca_lista = ["Todos"] + sorted(overview["Marca"].astype(str).dropna().unique().tolist())
            sel_marca = st.selectbox("Marca", marca_lista)
        with f4:
            if "Responsável" not in overview.columns:
                overview["Responsável"] = "N/D"
            resp_lista = ["Todos"] + sorted(overview["Responsável"].astype(str).dropna().unique().tolist())
            sel_resp = st.selectbox("Responsável", resp_lista)
        with f5:
            cat_lista = ["Todos"] + sorted(overview["Categoria"].astype(str).dropna().unique().tolist())
            sel_cat = st.selectbox("Categoria", cat_lista)
        with f6:
            status_lista = ["Todos"] + sorted(overview["Status"].astype(str).dropna().unique().tolist())
            sel_status = st.selectbox("Status", status_lista)
        with f7:
            ano_lista = ["Todos"] + sorted(overview["Ano"].astype(str).dropna().unique().tolist())
            sel_ano = st.selectbox("Ano", ano_lista)

    df_filtrado = overview.copy()
    if sel_projeto != "Todos": df_filtrado = df_filtrado[df_filtrado["Projeto"] == sel_projeto]
    if sel_mercado != "Todos": df_filtrado = df_filtrado[df_filtrado["Mercado"] == sel_mercado]
    if sel_marca != "Todos": df_filtrado = df_filtrado[df_filtrado["Marca"] == sel_marca]
    if sel_resp != "Todos": df_filtrado = df_filtrado[df_filtrado["Responsável"] == sel_resp]
    if sel_cat != "Todos": df_filtrado = df_filtrado[df_filtrado["Categoria"] == sel_cat]
    if sel_status != "Todos": df_filtrado = df_filtrado[df_filtrado["Status"] == sel_status]
    if sel_ano != "Todos": df_filtrado = df_filtrado[df_filtrado["Ano"] == sel_ano]

    qtd_em_estudo = len(df_filtrado[df_filtrado["Status"].str.contains("estudo", case=False, na=False)])
    qtd_em_execucao = len(df_filtrado[df_filtrado["Status"].str.contains("execução|andamento|atrasado", case=False, na=False)])
    qtd_atrasados = len(df_filtrado[df_filtrado["Status"].str.contains("atrasado", case=False, na=False)])
    qtd_no_prazo = qtd_em_execucao - qtd_atrasados
    
    desvios = pd.to_numeric(df_filtrado["Desvio"], errors='coerce').dropna()
    media_desvio = int(desvios.mean()) if not desvios.empty else 0
    
    ano_atual = str(date.today().year)
    qtd_lancados_ano = len(df_filtrado[(df_filtrado["Status"].str.contains("concluído|lançado", case=False, na=False)) & (df_filtrado["Ano"] == ano_atual)])

    m1, m2, m3, m4, m5, m6 = st.columns([0.9, 0.9, 1.0, 1.0, 1.4, 1.4])
    for column, title, value, background, foreground in (
        (m1, "No Prazo", qtd_no_prazo, "#009E49", "#FFFFFF"),
        (m2, "Atrasados", qtd_atrasados, "#E81123", "#FFFFFF"),
        (m3, "Em Estudo", qtd_em_estudo, "#B8B8B8", "#111111"),
        (m4, "Em Execução", qtd_em_execucao, "#FFF100", "#111111"),
        (m5, "Total de Projetos", len(df_filtrado), "#262730", "#FFFFFF"),
        (m6, "Lançados no Ano", qtd_lancados_ano, "#262730", "#FFFFFF"),
    ):
        with column:
            render_kpi_card(title, value, background, foreground)

    if "visao_lista_mestre" not in st.session_state:
        st.session_state.visao_lista_mestre = "Total"

    st.write("")
    b1, b2, b3 = st.columns(3)
    for column, label in (
        (b1, "Total"),
        (b2, "Projetos em Estudo"),
        (b3, "Projetos em Execução"),
    ):
        with column:
            if st.button(
                label,
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.visao_lista_mestre == label
                    else "secondary"
                ),
            ):
                st.session_state.visao_lista_mestre = label
                st.rerun()

    visao = st.session_state.visao_lista_mestre
    df_exibicao = df_filtrado.copy()
    status_normalizado = df_exibicao["Status"].astype("string").str.casefold()
    if visao == "Projetos em Estudo":
        df_exibicao = df_exibicao.loc[status_normalizado == "em estudo"].copy()
        if "Abertura Briefing" in df_exibicao.columns:
            abertura = pd.to_datetime(df_exibicao["Abertura Briefing"], errors="coerce")
            df_exibicao["Dias em Estudo"] = (pd.Timestamp.today().normalize() - abertura).dt.days
        columns = [
            "Código",
            "Projeto",
            "Marca",
            "Categoria",
            "Responsável",
            "Abertura Briefing",
            "Dias em Estudo",
        ]
    elif visao == "Projetos em Execução":
        execution_statuses = {"em andamento", "em execução", "atrasado"}
        df_exibicao = df_exibicao.loc[status_normalizado.isin(execution_statuses)].copy()
        df_exibicao["Atraso"] = df_exibicao["Status"].apply(
            lambda status: "🔴" if str(status).casefold() == "atrasado" else "🟢"
        )
        columns = [
            "Código",
            "Projeto",
            "Marca",
            "Categoria",
            "Responsável",
            "Progresso (%)",
            "Atraso",
            "Término",
        ]
    else:
        columns = [
            "Código",
            "Projeto",
            "Marca",
            "Mercado",
            "Categoria",
            "Responsável",
            "Status",
        ]

    display_names = {
        "Projeto": "Nome do Projeto",
        "Progresso (%)": "Progresso",
        "Término": "Conclusão",
    }
    valid_columns = [column for column in columns if column in df_exibicao.columns]
    display = df_exibicao[valid_columns].rename(columns=display_names).copy()
    if "Código" in display.columns:
        display["Código"] = display["Código"].fillna("—")
    if "Abertura Briefing" in display.columns:
        display["Abertura Briefing"] = (
            pd.to_datetime(display["Abertura Briefing"], errors="coerce")
            .dt.strftime("%d/%m/%Y")
            .fillna("N/D")
        )
    if "Conclusão" in display.columns:
        display["Conclusão"] = (
            pd.to_datetime(display["Conclusão"], errors="coerce")
            .dt.strftime("%d/%m/%Y")
            .fillna("N/D")
        )

    st.dataframe(
        display,
        hide_index=True,
        width="stretch",
        height=460,
        column_config={
            "Nome do Projeto": st.column_config.TextColumn("Nome do Projeto", width="large"),
            "Código": st.column_config.TextColumn("Código", width="small"),
            "Marca": st.column_config.TextColumn("Marca", width="small"),
            "Mercado": st.column_config.TextColumn("Mercado", width="small"),
            "Categoria": st.column_config.TextColumn("Categoria", width="small"),
            "Responsável": st.column_config.TextColumn("Responsável", width="small"),
            "Status": st.column_config.TextColumn("Status", width="small"),
            "Abertura Briefing": st.column_config.TextColumn("Abertura Briefing", width="small"),
            "Dias em Estudo": st.column_config.NumberColumn("Dias em Estudo", format="%d", width="small"),
            "Progresso": st.column_config.ProgressColumn(
                "Progresso", min_value=0, max_value=100, format="%d%%", width="small"
            ),
            "Atraso": st.column_config.TextColumn("Atraso", width="small"),
            "Conclusão": st.column_config.TextColumn("Conclusão", width="small"),
        },
    )

if __name__ == "__main__":
    show()