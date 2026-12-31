import pandas as pd
from decimal import Decimal


def pedidos_concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "concluido"].copy()

def receita_total(df: pd.DataFrame) -> pd.DataFrame:
    validos = pedidos_concluidos(df)
    return float(validos["receita"].sum())

def total_pedidos(df: pd.DataFrame) -> pd.DataFrame:
    return pedidos_concluidos(df)['pedido_id'].nunique()

def produtos_vendidos(df: pd.DataFrame) -> int:
    return int(pedidos_concluidos(df)["quantidade"].sum())

def clientes_unicos(df: pd.DataFrame) -> pd.DataFrame:
    return pedidos_concluidos(df)["cliente_id"].nunique()

def ticket_medio(df: pd.DataFrame) -> Decimal:
    pedidos = total_pedidos(df)
    if pedidos == 0:
        return 0.0
    return receita_total(df) / pedidos

def taxa_cancelamento(df: pd.DataFrame) -> Decimal:
    total = df["pedido_id"].nunique()
    cancelados = df.loc[
        df["status"] == "cancelado", "pedido_id"
    ].nunique()
    return (cancelados / total * 100) if total else 0.0

def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    validos = pedidos_concluidos(df)
    return (
        validos.groupby("mes", as_index=False)["receita"]
        .sum()
        .sort_values("mes")
    )

def receita_media_cliente(df: pd.DataFrame) -> Decimal:
    return receita_total(df=df) / clientes_unicos(df=df)

def receita_top_5_cidades(df: pd.DataFrame) -> pd.DataFrame:
    validos = pedidos_concluidos(df)
    df_top = (
        validos.groupby("cidade", as_index=False)["receita"]
        .sum()
        .nlargest(5, "receita")
        .sort_values("receita", ascending=False)
    )
    return df_top
