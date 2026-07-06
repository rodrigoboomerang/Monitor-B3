import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

# Configuração da página e layout responsivo em formato de tabela cheia
st.set_page_config(page_title="Monitor de Ativos B3", layout="wide", initial_sidebar_state="expanded")

st.title("📊 Monitor de Valorização de Ativos - B3")
st.markdown("Acompanhe o desempenho acumulado de ações, FIIs e ETFs em tempo real nos principais horizontes de investimento.")

# Inicialização da carteira base na sessão do utilizador
if "ativos" not in st.session_state:
    st.session_state.ativos = ["PETR4", "VALE3", "ITUB4", "WEGE3", "HGLG11"]

# Painel de controlo lateral (Sidebar)
st.sidebar.header("🛠️ Gerenciar Carteira")

# Campo para adição manual de novos ativos
novo_ativo = st.sidebar.text_input("Adicionar ativo (Ex: BBDC4, IVVB11):").upper().strip()
if st.sidebar.button("Adicionar Ativo", use_container_width=True):
    if novo_ativo:
        # Remove sufixo .SA caso o utilizador digite por hábito para evitar duplicidade interna
        limpo = novo_ativo.replace(".SA", "")
        if limpo not in st.session_state.ativos:
            st.session_state.ativos.append(limpo)
            st.toast(f"Ativo {limpo} adicionado!", icon="✅")
            st.rerun()
        else:
            st.sidebar.warning("Este ativo já se encontra na lista.")

st.sidebar.markdown("---")

# Campo para remoção manual de ativos existentes
if st.session_state.ativos:
    ativo_remover = st.sidebar.selectbox("Selecionar ativo para remover:", st.session_state.ativos)
    if st.sidebar.button("Remover Ativo", use_container_width=True):
        st.session_state.ativos.remove(ativo_remover)
        st.toast(f"Ativo {ativo_remover} removido.", icon="🗑️")
        st.rerun()
else:
    st.sidebar.info("Nenhum ativo monitorizado no momento.")

# Função central de processamento financeiro
def calcular_valorizacao_b3(tickers_lista):
    if not tickers_lista:
        return pd.DataFrame()
        
    # Higienização e mapeamento para formato internacional do Yahoo Finance (.SA)
    tickers_formatados = [f"{t}.SA" if not t.endswith(".SA") else t for t in tickers_lista]
    
    hoje = datetime.today()
    # Margem de segurança de dias para contornar feriados longos de 5 anos atrás
    cinco_anos_atras = hoje - timedelta(days=5*365 + 10) 
    
    # Download em lote (batch) otimizado para evitar requisições repetitivas ao servidor
    dados_brutos = yf.download(tickers_formatados, start=cinco_anos_atras, end=hoje, group_by='ticker', progress=False)
    
    linhas_relatorio = []
    
    for ticker_original, ticker_sa in zip(tickers_lista, tickers_formatados):
        try:
            # Isolamento do dataframe do ativo correspondente (trata retorno de lote único ou múltiplo)
            if len(tickers_formatados) == 1:
                df_ativo = dados_brutos
            else:
                if ticker_sa in dados_brutos.columns.levels[0]:
                    df_ativo = dados_brutos[ticker_sa]
                else:
                    continue
            
            # Garantia de tipo e limpeza de registos nulos no fechamento ajustado
            if not isinstance(df_ativo, pd.DataFrame) or df_ativo.empty:
                continue
                
            df_ativo = df_ativo.dropna(subset=['Adj Close'])
            if df_ativo.empty:
                continue
                
            preco_atual = float(df_ativo['Adj Close'].iloc[-1])
            
            # Definição dos marcos temporais retroativos
            periodos = {
                "Preço Atual": None,
                "1 Mês": hoje - timedelta(days=30),
                "6 Meses": hoje - timedelta(days=180),
                "1 Ano": hoje - timedelta(days=365),
                "3 Anos": hoje - timedelta(days=3*365),
                "5 Anos": hoje - timedelta(days=5*365)
            }
            
            status_ativo = {"Ativo": ticker_original.upper()}
            
            for nome_periodo, data_limite in periodos.items():
                if nome_periodo == "Preço Atual":
                    status_ativo[nome_periodo] = f"R$ {preco_atual:.2f}"
                    continue
                
                # Filtragem inteligente até a data histórica pretendida (pega o dia de pregão mais próximo)
                historico_ate_data = df_ativo[:data_limite]
                if not historico_ate_data.empty:
                    preco_historico = float(historico_ate_data['Adj Close'].iloc[-1])
                    rentabilidade = ((preco_atual - preco_historico) / preco_historico) * 100
                    status_ativo[nome_periodo] = f"{rentabilidade:+.2f}%"
                else:
                    status_ativo[nome_periodo] = "N/D"
                    
            linhas_relatorio.append(status_ativo)
        except:
            continue # Silencia falhas individuais de ativos corrompidos sem quebrar a UI
            
    return pd.DataFrame(linhas_relatorio)

# Renderização do Painel Central
if st.session_state.ativos:
    with st.spinner("Conectando à API da B3 e recalculando variações..."):
        df_final = calcular_valorizacao_b3(st.session_state.ativos)
        
    if not df_final.empty:
        df_final.set_index("Ativo", inplace=True)
        st.subheader("📈 Tabela Comparativa de Performance")
        st.dataframe(df_final, use_container_width=True)
        st.caption("Nota: As variações percentuais são calculadas com base no Preço de Fechamento Ajustado (já inclui proventos corporativos distribuídos como dividendos e JCP no período).")
    else:
        st.error("Nenhum dado pôde ser recuperado para os ativos listados. Verifique a grafia dos códigos.")
else:
    st.info("Utilize o menu lateral para adicionar ativos e iniciar o monitoramento dinâmico.")