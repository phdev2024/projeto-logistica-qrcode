import streamlit as st
import pandas as pd

def renderizar_tela_eventos():
    st.subheader("🎪 Acompanhamento de Pedidos — Eventos & MKT")
    st.caption("Conferência rápida de pedidos filtrados por Data do Evento/Entrega (partner_id) e Estabelecimento.")

    # 1. Ordem: Solicitar o upload da planilha exportada do ERP
    arquivo = st.file_uploader(
        "📥 Carregar Relatório de Pedidos (.xlsx)", 
        type=["xlsx", "xls"], 
        key="upload_eventos"
    )

    if not arquivo:
        st.info("💡 Selecione a planilha de pedidos para filtrar os atendimentos de Eventos e Marketing.")
        return

    try:
        # 2. Ordem: Ler o Excel e limpar espaços invisíveis nos nomes das colunas
        df = pd.read_excel(arquivo)
        df.columns = [str(c).strip() for c in df.columns]

        # 3. Ordem: Validar se as colunas essenciais existem na planilha
        if "partner_id" not in df.columns:
            st.error("⚠️ A coluna 'partner_id' (Data do Evento/Entrega) não foi encontrada nesta planilha.")
            st.write("Colunas encontradas:", list(df.columns))
            return

        col_ped = "numero_pedido" if "numero_pedido" in df.columns else ("Pedido" if "Pedido" in df.columns else df.columns[0])
        col_estab = "Estabelecimento" if "Estabelecimento" in df.columns else None

        if not col_estab:
            st.error("⚠️ A coluna 'Estabelecimento' não foi encontrada nesta planilha.")
            return

        # Identifica automaticamente a coluna da Base de Estoque
        col_base = None
        for candidata in ["Base", "Base de Estoque", "Base_Estoque", "base_estoque", "idBase", "Deposito"]:
            if candidata in df.columns:
                col_base = candidata
                break

        # 4. Ordem: Converter 'partner_id' para data real (tratando formato brasileiro DD/MM/AAAA)
        df["Data_Evento_Tratada"] = pd.to_datetime(df["partner_id"], dayfirst=True, errors="coerce").dt.date

        # Remove linhas onde a data veio vazia ou inválida
        df_validos = df.dropna(subset=["Data_Evento_Tratada"]).copy()

        # 5. Ordem: Filtrar Estabelecimento contendo 'evento', 'mkt' ou 'estoque movel' (sem diferenciar maiúsculas/acentos)
        texto_estab = (
            df_validos[col_estab]
            .astype(str)
            .str.lower()
            .str.normalize("NFKD")
            .str.encode("ascii", errors="ignore")
            .str.decode("utf-8")
        )
        
        filtro_categoria = texto_estab.str.contains("evento|mkt|estoque movel|pda", regex=True, na=False)
        df_eventos = df_validos[filtro_categoria].copy()

        if df_eventos.empty:
            st.warning("Nenhum pedido contendo 'Evento', 'MKT' ou 'Estoque Móvel' ou 'PDA' foi encontrado nesta planilha.")
            return

        # 6. Ordem: Criar o seletor de Data Específica com as datas reais encontradas
        datas_disponiveis = sorted(df_eventos["Data_Evento_Tratada"].unique())
        
        col_f1, col_f2 = st.columns([2, 1])
        with col_f1:
            data_escolhida = st.selectbox(
                "📅 Selecione a Data Específica (Evento / Entrega):",
                options=datas_disponiveis,
                format_func=lambda d: d.strftime("%d/%m/%Y")
            )

        # Filtra apenas os pedidos da data escolhida
        df_filtrado_data = df_eventos[df_eventos["Data_Evento_Tratada"] == data_escolhida].copy()

        # 7. Ordem: Consolidar 1 linha por pedido (removendo repetição de SKUs)
        df_filtrado_data[col_ped] = df_filtrado_data[col_ped].astype(str).str.strip()
        df_consolidado = df_filtrado_data.drop_duplicates(subset=[col_ped]).copy()

        with col_f2:
            st.metric("Pedidos Localizados", f"{len(df_consolidado)} pedidos")

        # 8. Ordem: Montar a tabela final apenas com as 3 colunas solicitadas
        colunas_exibir = [col_ped, col_estab]
        renomear = {
            col_ped: "Número do Pedido",
            col_estab: "Título (Estabelecimento)"
        }

        if col_base:
            colunas_exibir.append(col_base)
            renomear[col_base] = "Base de Estoque"
        else:
            df_consolidado["Base de Estoque"] = "Não informada na planilha"
            colunas_exibir.append("Base de Estoque")

        st.divider()
        st.write(f"### 📋 Pedidos para Conferência — {data_escolhida.strftime('%d/%m/%Y')}")
        
        st.dataframe(
            df_consolidado[colunas_exibir].rename(columns=renomear),
            use_container_width=True,
            hide_index=True
        )

    except Exception as e:
        st.error(f"Erro ao processar a planilha de eventos: {e}")