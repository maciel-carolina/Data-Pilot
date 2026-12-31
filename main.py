import pandas as pd
from src.app import main

df = pd.read_csv("dados/vendas.csv")

print(df.head())
print(df.shape)
print(df.dtypes)


# O argumento errors='coerce' transforma datas invalidas em nulo (NaT)
df['data'] = pd.to_datetime(df['data'], errors='coerce')

# Criação de variável: extrai o mês da data
df['mes'] = df['data'].dt.to_period('M').astype(str)

# Padronização de texto: remove espaços em branco extras e padroniza em minúsculas
df['status'] = df['status'].str.strip().str.lower()

# Remove linhas duplicadas idênticas
df = df.drop_duplicates()

# Calcula o faturamento total por linha de venda
df['receita'] = df['quantidade'] * df['preco_unitario']


# Cria a pasta de saída caso ela não exista
#os.makedirs("data_processed", exist_ok=True)

# Salva o DataFrame limpo em um novo arquivo CSV
# index=False evita que o pandas crie uma coluna extra de números sem nome
df.to_csv("dados_processados/vendas_limpas.csv", index=False, decimal=",", sep=";")
print("\n[Sucesso] O dado limpo foi salvo em 'dados_processados/vendas_limpas.csv'")

main()