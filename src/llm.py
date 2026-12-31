import os
import json
from decimal import Decimal
from typing import cast
import pandas as pd
from openrouter import OpenRouter
from openrouter.components import ChatFunctionToolFunctionTypedDict, ChatMessagesTypedDict
from dotenv import load_dotenv

from src.metricas import ( receita_total, 
                           total_pedidos, 
                           ticket_medio,
                           receita_por_mes,
                           pedidos_concluidos,
                           produtos_vendidos,
                           taxa_cancelamento,
                           clientes_unicos,
                           receita_media_cliente,
                           receita_top_5_cidades
                        )


MODELO_PADRAO = "openrouter/free"
MAX_INTERACAO_FERRAMENTAS_POR_RODADA = 3

FERRAMENTAS: list[ChatFunctionToolFunctionTypedDict] = [
    {
     "type":"function",
     "function": {
         "name":"vendas_sumarizadas",
         "description":"Retorna os principais indicadores consolidados das vendas",
         "parameters": {"type":"object", "properties":{}}
        }
     },
     {
          "type":"function",
          "function": {
              "name": "receita_por_mes",
              "description": "Retorna a receita de pedidos concluídos agrupada por mês",
              "parameters": {"type":"object", "properties":{}}
            }
     },
     {
        "type": "function",
        "function": {
            "name": "taxa_cancelamento",
            "description": "Retorna a taxa de cancelamento dos pedidos, em percentual",
            "parameters": {"type":"object", "properties":{}}
        }
     },
     {
        "type": "function",
        "function": {
            "name": "receita_top_5_cidades",
            "description": "Retorna as 5 cidades com maior valor de receita",
            "parameters": {"type":"object", "properties":{}}
        }
    }
]


def executar_ferramenta(nome: str, df: pd.DataFrame) -> dict[str, object]:
    ferramentas: dict[str, callable[[], dict[str, object]]] = {
        "vendas_sumarizadas": lambda: {
            "pedidos_concluidos": len(pedidos_concluidos(df)),
            "receita_total": float(receita_total(df)),
            "total_pedidos": total_pedidos(df),
            "produtos_vendidos": produtos_vendidos(df),
            "clientes_unicos": clientes_unicos(df),
            "ticket_medio": float(ticket_medio(df)),
            "receita_media_cliente": float(receita_media_cliente(df))
        },
        "receita_por_mes": lambda: {
            "receita_por_mes": receita_por_mes(df).to_dict(orient="records")
        },
        "taxa_cancelamento": lambda: {"taxa_cancelamento": taxa_cancelamento(df)},
        "receita_top_5_cidades": lambda: {
            "receita_top_5_cidades": receita_top_5_cidades(df).to_dict(orient="records")
        }
    }
    ferramenta = ferramentas.get(nome)
    return ferramenta() if ferramenta else {"error": f"Ferramenta desconhecida: {nome}"}

def executar_agente(cliente: OpenRouter, questao: str, df: pd.DataFrame) -> str:
    mensagens: list[ChatMessagesTypedDict] = [
        {
            "role":"system",
            "content": (
                "Você é um agente de análise de vendas. Responda em português do Brasil"
                "sem inventar dados. Use as ferramentas quando precisar de dados; elas são "
                "a única fonte permitida"
            ),
        },
        {"role": "user", "content": questao}
    ]

    for _ in range(MAX_INTERACAO_FERRAMENTAS_POR_RODADA):
        resposta = cliente.chat.send(
            model=os.getenv("OPENROUTER_MODEL", MODELO_PADRAO),
            messages=mensagens,
            tools=FERRAMENTAS,
            tool_choice="auto"
        )
        mensagem = resposta.choices[0].message
        ferramentas_chamadas = mensagem.tool_calls or []
        if not ferramentas_chamadas:
            return (
                mensagem.content if isinstance(mensagem.content, str) else "O modelo não retornou uma resposta válida"
            )
        mensagens.append(
            cast(
                ChatMessagesTypedDict,
                cast(object, mensagem.model_dump(exclude_none=True))
            )
        )
        for ferramenta_chamada in ferramentas_chamadas:
            try:
                json.loads(ferramenta_chamada.function.arguments)
            except json.JSONDecodeError:
                result = {"error": "Argumentos inválidos para a ferramenta"}
            else:
                result = executar_ferramenta(ferramenta_chamada.function.name, df)

            mensagens.append(
                {
                    "role": "tool",
                    "tool_call_id": ferramenta_chamada.id,
                    "content": json.dumps(
                        result, ensure_ascii=False, default=_json_default
                    )
                }
            )
    return "Não foi possível concluir a análise no número permitido de consultas"

def chamar_openrouter(questao: str, df: pd.DataFrame):
    _ = load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return "Defina OPENROUTER_API_KEY para conversar com os dados"

    try:
         with OpenRouter(api_key=api_key) as cliente:
             return executar_agente(cliente=cliente, questao=questao, df=df)
    except Exception as exc:
        print(exc)
        return "Não foi possível conectar ao OpenRouter. Tente novamente."

def _json_default(valor: object) -> str:
    if isinstance(valor, Decimal):
        return str(valor)
    raise TypeError(f"Unsupported value: {type(valor).__name__}")