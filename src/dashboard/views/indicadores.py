import altair as alt
import pandas as pd
import streamlit as st
from src.dashboard.data import load_indicator_data

def _situacao(valor, parcial=False) -> str:
    if pd.isna(valor):
        return "Sem dado"
    if parcial:
        return "Sem mês completo"
    return "Em dia" if valor >= 1 else "Atrasado"

def icpp_tab(icpp: pd.DataFrame) -> None:
    st.caption(
        "ICPP = realizado acumulado / previsto acumulado. Valores a partir de 1,0 indicam projeto em dia "
        "ou adiantado; abaixo de 1,0, atraso físico. O último mês de cada projeto é parcial quando a "
        "data de referência não é o fim do mês."
    )
    projects = sorted(icpp["Projeto"].dropna().unique().tolist())
    # Situação atual: último mês completo; só usa o mês parcial se o projeto ainda não tiver nenhum completo.
    ordered = icpp.sort_values(["Projeto", "Month"])
    complete = ordered.loc[~ordered["MesParcial"]].groupby("Projeto").tail(1)
    only_partial = ordered.loc[~ordered["Projeto"].isin(complete["Projeto"])].groupby("Projeto").tail(1)
    latest = pd.concat([complete, only_partial], ignore_index=True)
    latest = latest.assign(
        Situação=[_situacao(v, p) for v, p in zip(latest["ICPP"], latest["MesParcial"])]
    )
    latest = latest.sort_values(["MesParcial", "ICPP"])
    chart_data = latest.dropna(subset=["ICPP"]).copy()
    if not chart_data.empty:
        st.subheader("ICPP por projeto — situação mais recente")
        chart_data["Conformidade"] = chart_data["ICPP"].ge(1.0).map(
            {True: "Conforme", False: "Abaixo da meta"}
        )
        bars = (
            alt.Chart(chart_data)
            .mark_bar()
            .encode(
                x=alt.X("ICPP:Q", title="ICPP", scale=alt.Scale(domainMin=0)),
                y=alt.Y(
                    "Projeto:N",
                    sort="-x",
                    title=None,
                    axis=alt.Axis(labelLimit=280),
                ),
                color=alt.Color(
                    "Conformidade:N",
                    title="Meta",
                    scale=alt.Scale(
                        domain=["Conforme", "Abaixo da meta"],
                        range=["#2ECC71", "#E74C3C"],
                    ),
                ),
                tooltip=["Projeto", "ICPP", "Situação"],
            )
        )
        values = (
            alt.Chart(chart_data)
            .mark_text(align="left", baseline="middle", dx=4, color="white")
            .encode(
                x="ICPP:Q",
                y=alt.Y("Projeto:N", sort="-x"),
                text=alt.Text("ICPP:Q", format=".2f"),
            )
        )
        target = (
            alt.Chart(pd.DataFrame({"ICPP": [1.0]}))
            .mark_rule(color="#E74C3C", strokeDash=[4, 4])
            .encode(x="ICPP:Q")
        )
        st.altair_chart(
            (bars + target + values).properties(
                height=max(180, 34 * len(chart_data))
            ),
            width="stretch",
        )

    st.dataframe(
        latest[["Projeto", "Month", "DataReferencia", "PrevistoAcumulado", "RealizadoAcumulado", "ICPP", "Situação", "MesParcial"]]
        .rename(columns={"Month": "Mês", "DataReferencia": "Data de referência", "MesParcial": "Mês parcial"}),
        hide_index=True,
        use_container_width=True,
        column_config={
            "PrevistoAcumulado": st.column_config.NumberColumn(
                "Previsto Acumulado (%)", format="%.1f"
            ),
            "RealizadoAcumulado": st.column_config.NumberColumn(
                "Realizado Acumulado (%)", format="%.1f"
            ),
        },
    )

    selected = st.multiselect("Projetos no gráfico", projects, default=projects[:3])
    if not selected:
        st.info("Selecione ao menos um projeto para ver a evolução do ICPP.")
        return
    data = icpp.loc[icpp["Projeto"].isin(selected)]
    months = sorted(data["Month"].unique().tolist())
    line = (
        alt.Chart(data)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("Month:N", title="Mês", sort=months, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("ICPP:Q", title="ICPP", scale=alt.Scale(domain=[0, 1.2])),
            color=alt.Color("Projeto:N", title="Projeto"),
            tooltip=["Projeto", "Month", "PrevistoAcumulado", "RealizadoAcumulado", "ICPP"],
        )
    )
    target = alt.Chart(pd.DataFrame({"y": [1.0]})).mark_rule(strokeDash=[6, 4], color="#ef4444").encode(y="y:Q")
    st.altair_chart((line + target).properties(height=380), width="stretch")

def ipp_tab(ipp: pd.DataFrame) -> None:
    st.caption(
        "IPP = projetos que concluíram todas as atividades previstas no mês / projetos ativos no mês x 100. "
        "Um projeto fica fora do grupo conforme se uma única atividade vencida estiver incompleta."
    )
    months = sorted(ipp["Month"].unique().tolist())
    chart = (
        alt.Chart(ipp)
        .mark_bar(color="#2563eb")
        .encode(
            x=alt.X("Month:N", title="Mês", sort=months, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("IPP:Q", title="IPP (%)", scale=alt.Scale(domain=[0, 100])),
            tooltip=["Month", "ProjetosAtivos", "ProjetosConformes", "IPP"],
        )
        .properties(height=360)
    )
    st.altair_chart(chart, width="stretch")
    st.dataframe(
        ipp.rename(columns={"Month": "Mês", "ProjetosAtivos": "Projetos ativos", "ProjetosConformes": "Projetos conformes"}),
        hide_index=True,
        use_container_width=True,
    )

def iap_tab(iap: pd.DataFrame) -> None:
    st.caption(
        "IAP = atividades do setor concluídas no mês / atividades do setor previstas no mês x 100. "
        "Consideram-se apenas setores internos (sem Cliente e sem atividades sem recurso)."
    )
    months = sorted(iap["Month"].unique().tolist())
    sectors = sorted(iap["Setor"].unique().tolist())
    heat = (
        alt.Chart(iap)
        .mark_rect()
        .encode(
            x=alt.X("Month:N", title="Mês", sort=months, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("Setor:N", title="Setor", sort=sectors),
            color=alt.Color("IAP:Q", title="IAP (%)", scale=alt.Scale(domain=[0, 100], scheme="redyellowgreen")),
            tooltip=["Setor", "Month", "AtividadesPlanejadas", "AtividadesRealizadas", "IAP"],
        )
        .properties(height=max(120, 48 * len(sectors)))
    )
    st.altair_chart(heat, width="stretch")
    summary = (
        iap.groupby("Setor", as_index=False)[["AtividadesPlanejadas", "AtividadesRealizadas"]].sum()
        .assign(IAP=lambda d: (d["AtividadesRealizadas"] / d["AtividadesPlanejadas"] * 100).round(1))
        .sort_values("IAP")
    )
    st.dataframe(summary, hide_index=True, use_container_width=True)

def show() -> None:
    st.title("Indicadores: ICPP, IPP e IAP")
    try:
        icpp, ipp, iap = load_indicator_data()
    except (FileNotFoundError, ValueError) as error:
        st.error(
            f"Não foi possível carregar os indicadores: {error}. "
            "Execute `python src/main.py --completo` para gerá-los."
        )
        st.stop()

    tab_icpp, tab_ipp, tab_iap = st.tabs(["ICPP por projeto", "IPP do portfólio", "IAP por setor"])
    for tab, dados, desenhar, nome in (
        (tab_icpp, icpp, icpp_tab, "ICPP"),
        (tab_ipp, ipp, ipp_tab, "IPP"),
        (tab_iap, iap, iap_tab, "IAP"),
    ):
        with tab:
            if dados.empty:
                st.info(f"Sem dados de {nome}.")
            else:
                desenhar(dados)

if __name__ == "__main__":
    show()