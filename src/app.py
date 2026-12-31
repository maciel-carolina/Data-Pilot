import pandas as pd
import streamlit as st
import plotly.express as px

from src.metricas import ( receita_total, 
                       total_pedidos, 
                       ticket_medio,
                       receita_por_mes,
                       receita_media_cliente,
                       receita_top_5_cidades )
from src.llm import chamar_openrouter


@st.cache_data
def carregar_dados():
    return pd.read_csv("dados_processados/vendas_limpas.csv", decimal=",", sep=";")


def dashboard():
    df = carregar_dados()

    with st.sidebar:
        st.subheader(":material/tune: Controle")
        st.caption("Filtre a visualização")
        categorias = st.pills(
            "Categorias",
            sorted(df["categoria"].unique()),
            selection_mode="multi",
            width="stretch",
            key="categories"
        )

    df_filtrado = df[df["categoria"].isin(categorias)] if categorias else df
    

    data = receita_por_mes(df_filtrado)

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        with st.container(gap="xxsmall"):
            st.title(":material/space_dashboard: :violet[DataPilot]", anchor=False)
            st.caption("Visão consolidada das vendas por categoria e período.")
        st.badge("Painel de Vendas", icon=":material/space_dashboard:", color="violet")

    st.space("small")

    painel_receita, painel_secundario = st.columns([1.65, 1])
    painel_receita.metric(
        ":violet-badge[:material/paid: Receita total]",
        f"R$ {receita_total(df_filtrado):,.2f}",
        border=True,
        height=200,
        chart_data=data["receita"],
        chart_type="area"
    )
    with painel_secundario:
        st.metric(
            ":blue-badge[:material/receipt_long: Pedidos]",
            total_pedidos(df_filtrado),
            border=True,
            height=132
        )
        st.metric(
            ":green-badge[:material/analytics: Ticket médio]",
            f"R$ {ticket_medio(df_filtrado):,.2f}",
            border=True,
            height=132
        )
        st.metric(
            ":yellow-badge[:material/analytics: Receita Média Cliente]",
            f"R$ {receita_media_cliente(df_filtrado):,.2f}",
            border=True,
            height=132
        )

    st.space("small")

    fig = px.line(data, x="mes", y="receita", markers=True)
    fig.update_traces(
        line={"color": "#cba6f7", "width": 3},
        marker={"color": "#b4befe", "size": 7},
        fill="tozeroy",
        fillcolor="rgba(203, 166, 247, 0.08)"
    )
    fig.update_layout(
        height=300,
        margin={"l": 20, "r": 20, "t":20, "b":16},
        hovermode="x unified",
        xaxis_title=None,
        yaxis_title=None,
    )
    fig.update_yaxes(
        tickprefix="R$ ",
        tickformat="~s"
    )

    with st.container(border=True):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.subheader(
                ":material/show_chart: Receita por mês"
            )
            st.badge(
                "Mensal",
                color="blue"
            )
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False, "scrolZoom": False}
        )

    st.space("small")

    figTopBar = px.bar(receita_top_5_cidades(df_filtrado), x="receita", y="cidade", orientation="h", text_auto=".2s")
    figTopBar.update_yaxes(autorange="reversed", title=None)
    with st.container(border=True):
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.subheader(
                ":material/show_chart: Top 5 cidades"
            )
            st.badge(
                "Cidade",
                color="blue"
            )
        st.plotly_chart(
            figTopBar,
            width="stretch",
            config={"displayModeBar": False, "scrolZoom": False}
        )       
def data_chat():
    st.markdown(
        """
            <style>
                [data-testid="stChatMessage"] p { font-size: 1.15rem; line-height: 1.7; }
                [data-testid="stChatInput"] textarea { font-size: 1.1rem; }
            </style>
        """,
        unsafe_allow_html=True,
    )
    st.title(":material/forum: :violet[Converse com os dados]", anchor=False)
    st.caption("Pergunte sobre os indicadores calculados no painel.")

    mensagens = st.session_state.setdefault("data_chat_messages", [])
    for mensagem in mensagens:
        with st.chat_message(mensagem["role"], avatar=mensagem.get("avatar")):
            st.write(mensagem["content"])

    if questao := st.chat_input("Faça uma pergunta sobre os dados", submit_mode="disable"):
        mensagens.append({"role": "user", "content": questao})
        with st.chat_message("user"):
            st.write(questao)

        with st.chat_message("assistant", avatar=":material/robot_2:"):
            with st.spinner("Consultando os dados...."):
                resposta = chamar_openrouter(questao=questao, df=carregar_dados())
            st.write(resposta)
        mensagens.append({"role":"assistant", "content": resposta, "avatar":":material/robot_2:"})

# if __name__ == "__main__":
#     main()

def main():
    st.set_page_config(
        page_title="DataPilot",
        page_icon=":material/analytics:",
        layout="wide"
    )

    pagina = st.navigation(
        {
            "Análise": [
                st.Page(dashboard, title="Painel", icon=":material/bar_chart:", url_path="painel", default=True),
                st.Page(data_chat, title="Converse com os dados", icon=":material/forum:", url_path="chat"),

            ]
        }
    )
    pagina.run()