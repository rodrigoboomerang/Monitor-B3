import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

# Configuração da página do Streamlit
st.set_page_config(page_title="Monitor de Ativos B3", layout="wide")
st.title("📊 Monitor de Valorização de Ativos - B3")
st.write("Acompanhe o desempenho acumulado de suas ações e FIIs em tempo real.")

# --- GERENCIAMENTO DE ATIVOS ---
# Inicializa a lista de ativos padrão na sessão do usuário
if "ativos" not in st.session_state:
    st.session_state.ativos = ["PETR4.SA", "VALE3.SA", "ITUB4.SA", "WEGE3.SA", "IVVB11.SA"]

# Interface para adicionar/remover ativos
st.sidebar.header("🛠️ Gerenciar Carteira")

# Campo para adicionar novo ativo
novo_ativo = st.sidebar.text_input("Adicionar ativo (Ex: BBDC4.SA):").upper().strip()
if st.sidebar.button("Adicionar"):
    if novo_ativo and novo_ativo not in st.session_state.ativos:
        st.session_state.ativos.append(novo_ativo)
        st.toast(f"{novo_ativo} adicionado com sucesso!")
    elif novo_ativo in st.session_state.ativos:
        st.sidebar.warning("Este ativo já está na lista.")

# Campo para remover ativo
if st.session_state.ativos:
    ativo_para_remover = st.sidebar.selectbox("Remover ativo:", st.session_state.ativos)
    if st.sidebar.button("Remover"):
        st.session_state.ativos.remove(ativo_para_remover)
        st.toast(f"{ativo_para_remover} removido!")
        st.rerun()
else:
    st.sidebar.info("Nenhum ativo na lista.")

# --- FUNÇÃO PARA CALCULAR VALORIZAÇÃO ---
def calcular_valorizacao(tickers):
    if not tickers:
        return pd.DataFrame()
    
    dados_finais = []
    
    # Define a data final (hoje) e a data inicial máxima necessária (5 anos atrás)
    hoje = datetime.today()
    cinco_anos_atras = hoje - timedelta(days=5*365)
    
    # Baixa os dados em lote para ser mais rápido
    dados = yf.download(tickers, start=cinco_anos_atras, end=hoje, group_by='ticker', progress=False)
    
    # Caso seja apenas 1 ativo, o yfinance muda a estrutura do DataFrame, ajustamos aqui:
    if len(tickers) == 1:
        dados = {tickers[0]: dados}

    for ticker in tickers:
        try:
            # Seleciona o histórico do ativo específico
            df_ativo = dados[ticker] if len(tickers) > 1 else dados
            df_ativo = df_ativo.dropna(subset=['Adj Close'])
            
            if df_ativo.empty:
                continue
                
            preco_atual = df_ativo['Adj Close'].iloc[-1]
            
            # Dicionário com os períodos e os dias aproximados para trás
            periodos = {
                "Preço Atual (R$)": None,
                "1 Mês": hoje - timedelta(days=30),
                "6 Meses": hoje - timedelta(days=180),
                "1 Ano": hoje - timedelta(days=365),
                "3 Anos": hoje - timedelta(days=3*365),
                "5 Anos": hoje - timedelta(days=5*365)
            }
            
            linha = {"Ativo": ticker.replace(".SA", "")}
            
            for periodo, data_alvo in periodos.items():
                if periodo == "Preço Atual (R$)":
                    linha[periodo] = round(preco_atual, 2)
                    continue
                
                # Encontra o preço mais próximo da data passada cadastrada
                precos_passados = df_ativo[:data_alvo]
                if not precos_passados.empty:
                    preco_passado = precos_passados['Adj Close'].iloc[-1]
                    # Calcula a variação percentual
                    variacao = ((preco_atual - preco_passado) / preco_passado) * 100
                    linha[periodo] = f"{variacao:+.2f}%"
                else:
                    linha[periodo] = "N/D" # Dados insuficientes para o período
                    
            dados_finais.append(linha)
        except Exception as e:
            st.error(f"Erro ao processar o ativo {ticker}: {e}")
            
    return pd.DataFrame(dados_finais)

# --- CORPO PRINCIPAL ---
if st.session_state.ativos:
    with st.spinner("Atualizando cotações em tempo real..."):
        df_resultado = calcular_valorizacao(st.session_state.ativos)
    
    if not df_resultado.empty:
        # Configurando índice para visualização limpa
        df_resultado.set_index("Ativo", inplace=True)
        
        # Exibe a tabela interativa
        st.subheader("📈 Tabela de Rendimentos")
        st.dataframe(df_resultado, use_container_width=True)
        
        st.caption("Nota: Os valores utilizam o preço de fechamento ajustado (Adj Close), que já inclui o pagamento de dividendos e proventos. Lembre-se de adicionar '.SA' para ativos brasileiros (ex: VALE3.SA).")
    else:
        st.warning("Não foi possível carregar dados para os ativos informados.")
else:
    st.info("Adicione ativos na barra lateral para começar o monitoramento.")