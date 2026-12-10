import json
from datetime import datetime
import streamlit as st
from servicos.pdf_etiquetas import gerar_pdf_etiquetas


def _montar_unidades(codigo, descricao, total_unidades, qtd_padrao, grupos_diferentes, inicio, fim):
    """Função auxiliar compartilhada entre Nova Emissão e Reimpressão."""
    total_diferentes = sum(int(g.get("unidades", 0) or 0) for g in grupos_diferentes)
    total_padrao = int(total_unidades) - total_diferentes
    proximo_numero = total_padrao + 1

    grupos_calc = []
    for g in grupos_diferentes:
        qtd_u = int(g["unidades"])
        grupos_calc.append({
            "inicio": proximo_numero,
            "fim": proximo_numero + qtd_u - 1,
            "quantidade": int(g["quantidade"])
        })
        proximo_numero += qtd_u

    dados_unidades = []
    for numero in range(int(inicio), int(fim) + 1):
        volumes = int(qtd_padrao)
        for grupo in grupos_calc:
            if grupo["inicio"] <= numero <= grupo["fim"]:
                volumes = grupo["quantidade"]
                break
        dados_unidades.append({
            "numero": numero,
            "codigo": codigo,
            "descricao": descricao,
            "volumes": volumes,
        })
    return dados_unidades, total_padrao, grupos_calc


def renderizar_tela_ccm(database=None, usuario_logado="Operador"):
    st.subheader("🖨️ Emissão de Etiquetas — CCM e Outros Clientes")
    st.caption("Geração e reimpressão de identificação de Paletes e Gaiolas (10 x 5 cm ou A4).")

    aba_emissao, aba_reimpressao = st.tabs(["🆕 Nova Emissão", "🔄 Reimpressão (Histórico)"])

    # =========================================================================
    # ABA 1: NOVA EMISSÃO
    # =========================================================================
    with aba_emissao:
        col1, col2, col3 = st.columns([2, 1.5, 1.5])
        with col1:
            cliente = st.text_input("Cliente", value="CCM", placeholder="Ex: CCM, Cliente X...")
        with col2:
            nf = st.text_input("Número da NF", placeholder="Ex: 271463")
        with col3:
            formato = st.selectbox("Formato da Impressão", ["10 x 5 cm", "A4"])

        col4, col5, col6 = st.columns([1.5, 1.5, 1.5])
        with col4:
            tipo_unidade = st.selectbox("Tipo de Unidade", ["Palete", "Gaiola"])
        with col5:
            total_unidades = st.number_input(
                f"Total de {tipo_unidade.lower()}s",
                min_value=1,
                step=1,
                value=1
            )
        with col6:
            modo_emissao = st.radio(
                "Intervalo de Emissão",
                ["Todas as unidades", "Intervalo específico"],
                horizontal=False
            )

        if modo_emissao == "Todas as unidades":
            inicio = 1
            fim = total_unidades
        else:
            col_i1, col_i2, _ = st.columns([1, 1, 2])
            with col_i1:
                inicio = st.number_input("Número inicial", min_value=1, max_value=total_unidades, value=1, step=1)
            with col_i2:
                fim = st.number_input("Número final", min_value=inicio, max_value=total_unidades, value=total_unidades, step=1)

        st.divider()
        st.markdown("##### 📦 Dados Comuns e Quantidades por Unidade")

        col_p1, col_p2, col_p3 = st.columns([1.5, 1.5, 2])
        with col_p1:
            codigo = st.text_input("Código / SKU", placeholder="Ex: 0329.9534")
        with col_p2:
            tipo_descricao = st.selectbox("Tipo de Descrição", ["Tamanho", "Produto"])
        with col_p3:
            descricao = st.text_input(f"{tipo_descricao} (opcional)", placeholder=f"Informe o {tipo_descricao.lower()}...")

        col_q1, col_q2 = st.columns([1.5, 2])
        with col_q1:
            tipo_quantidade = st.selectbox("Tipo de Quantidade", ["Volumes", "Fardos"])
        with col_q2:
            quantidade_padrao = st.number_input(
                f"Quantidade padrão de {tipo_quantidade.lower()} por {tipo_unidade.lower()}",
                min_value=1,
                step=1,
                value=None,
                placeholder="Digite a quantidade...",
                key="ccm_quantidade_padrao",
            )

        tem_diferentes = st.checkbox(f"Existem {tipo_unidade.lower()}s com quantidade diferente?")
        grupos_diferentes = []

        if tem_diferentes:
            total_grupos = st.number_input(
                "Quantos grupos com quantidades diferentes existem?",
                min_value=1,
                step=1,
                value=1,
                key="ccm_total_grupos",
            )
            for grupo in range(1, total_grupos + 1):
                st.markdown(f"**Grupo diferente {grupo}**")
                cg1, cg2, _ = st.columns([1.5, 1.5, 2])
                with cg1:
                    quantidade_unidades = st.number_input(
                        f"Qtd de {tipo_unidade.lower()}s neste grupo",
                        min_value=1,
                        step=1,
                        value=None,
                        key=f"ccm_unidades_grupo_{grupo}",
                    )
                with cg2:
                    quantidade_grupo = st.number_input(
                        f"{tipo_quantidade} por {tipo_unidade.lower()} neste grupo",
                        min_value=1,
                        step=1,
                        value=None,
                        key=f"ccm_quantidade_grupo_{grupo}",
                    )
                grupos_diferentes.append({"unidades": quantidade_unidades, "quantidade": quantidade_grupo})

        st.divider()

        # Validação
        erros = []
        if not cliente.strip():
            erros.append("Informe o nome do Cliente.")
        if not nf.strip():
            erros.append("Informe o número da NF.")
        if not codigo.strip():
            erros.append("Informe o Código / SKU.")
        if quantidade_padrao is None:
            erros.append(f"Informe a quantidade padrão de {tipo_quantidade.lower()} por {tipo_unidade.lower()}.")

        for indice, grupo in enumerate(grupos_diferentes, start=1):
            if grupo["unidades"] is None:
                erros.append(f"Informe quantos {tipo_unidade.lower()}s há no grupo diferente {indice}.")
            if grupo["quantidade"] is None:
                erros.append(f"Informe a quantidade de {tipo_quantidade.lower()} no grupo diferente {indice}.")

        total_diferentes = sum(grupo["unidades"] or 0 for grupo in grupos_diferentes)
        if total_diferentes > total_unidades:
            erros.append(f"A soma das unidades nos grupos diferentes ({total_diferentes}) ultrapassa o total de {total_unidades}.")

        if erros:
            st.warning("⚠️ **Preencha os campos obrigatórios para liberar a emissão:**")
            for erro in erros:
                st.write(f"- {erro}")
        else:
            dados_unidades, total_padrao, grupos_calc = _montar_unidades(
                codigo, descricao, total_unidades, quantidade_padrao, grupos_diferentes, inicio, fim
            )

            col_res1, col_res2 = st.columns([2, 1])
            with col_res1:
                st.info(
                    f"📋 **Resumo da Distribuição:**\n\n"
                    + (f"• **Unidades 01 a {total_padrao:02d}:** {quantidade_padrao} {tipo_quantidade.lower()} por {tipo_unidade.lower()}\n\n" if total_padrao > 0 else "")
                    + "\n\n".join([
                        f"• **Unidades {g['inicio']:02d} a {g['fim']:02d}:** {g['quantidade']} {tipo_quantidade.lower()} por {tipo_unidade.lower()}"
                        for g in grupos_calc
                    ])
                )
            with col_res2:
                quantidade_etiquetas = fim - inicio + 1
                st.metric(
                    label=f"Etiquetas ({formato})",
                    value=f"{quantidade_etiquetas} un",
                    delta=f"Seq: {inicio:02d}/{total_unidades:02d} até {fim:02d}/{total_unidades:02d}"
                )

            if st.button("🚀 Gerar e Salvar Etiquetas (PDF)", type="primary"):
                with st.spinner("Gerando PDF e registrando no histórico..."):
                    arquivo_pdf = gerar_pdf_etiquetas(
                        cliente=cliente,
                        nf=nf,
                        tipo_unidade=tipo_unidade,
                        tipo_descricao=tipo_descricao,
                        total_unidades=total_unidades,
                        dados_unidades=dados_unidades,
                        formato=formato,
                        tipo_quantidade=tipo_quantidade,
                    )

                    # Registra o lote no Google Sheets / SQLite para permitir reimpressão futura
                    if database and hasattr(database, "salvar_lote_ccm"):
                        data_agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                        linha_registro = [
                            data_agora,
                            cliente.strip().upper(),
                            nf.strip(),
                            codigo.strip().upper(),
                            tipo_descricao,
                            descricao.strip().upper(),
                            tipo_unidade,
                            int(total_unidades),
                            tipo_quantidade,
                            int(quantidade_padrao),
                            json.dumps(grupos_diferentes, ensure_ascii=False),
                            f"{formato} | {usuario_logado}"
                        ]
                        database.salvar_lote_ccm(linha_registro)

                    nome_arquivo = f"Etiquetas_{cliente.strip().replace(' ', '_')}_NF_{nf.strip()}.pdf"
                    st.success(f"✅ Arquivo **{nome_arquivo}** gerado e salvo no histórico!")
                    st.download_button(
                        label="📥 Baixar PDF para Impressão",
                        data=arquivo_pdf,
                        file_name=nome_arquivo,
                        mime="application/pdf",
                    )

    # =========================================================================
    # ABA 2: REIMPRESSÃO (HISTÓRICO SALVO)
    # =========================================================================
    with aba_reimpressao:
        st.markdown("##### 🔍 Consultar Emissões Anteriores")

        if not database or not hasattr(database, "listar_lotes_ccm"):
            st.info("Histórico de reimpressão indisponível no momento.")
            return

        df_hist = database.listar_lotes_ccm()
        if df_hist.empty:
            st.info("💡 Nenhuma etiqueta CCM foi salva no histórico ainda. Gere uma emissão na aba ao lado.")
            return

        # Ordena mais recentes no topo
        df_hist = df_hist.iloc[::-1].reset_index(drop=True)

        filtro_nf = st.text_input("Filtrar por Número da NF ou Cliente:", placeholder="Digite a NF...")
        if filtro_nf.strip():
            termo = filtro_nf.strip().lower()
            mask = (
                df_hist["NF"].astype(str).str.lower().str.contains(termo, na=False)
                | df_hist["Cliente"].astype(str).str.lower().str.contains(termo, na=False)
            )
            df_exibir = df_hist[mask].reset_index(drop=True)
        else:
            df_exibir = df_hist

        if df_exibir.empty:
            st.warning("Nenhum registro encontrado para esse filtro.")
            return

        st.dataframe(
            df_exibir[["Data_Emissao", "Cliente", "NF", "Codigo", "Descricao", "Tipo_Unidade", "Total_Unidades", "Formato_Usuario"]],
            use_container_width=True,
            hide_index=True
        )

        st.divider()
        st.markdown("##### 🖨️ Selecionar Lote para Reimprimir")

        opcoes_lote = [
            f"{row['Data_Emissao']} | {row['Cliente']} | NF: {row['NF']} | Cód: {row['Codigo']} ({row['Total_Unidades']} {row['Tipo_Unidade']}s)"
            for _, row in df_exibir.iterrows()
        ]
        indice_sel = st.selectbox("Escolha a emissão:", range(len(opcoes_lote)), format_func=lambda i: opcoes_lote[i])
        registro = df_exibir.iloc[indice_sel]

        total_u = int(registro["Total_Unidades"])
        col_r1, col_r2, col_r3 = st.columns([1.5, 1, 1])
        with col_r1:
            formato_reimp = st.selectbox(
                "Formato de Reimpressão:",
                ["10 x 5 cm", "A4"],
                index=0 if "10 x 5" in str(registro["Formato_Usuario"]) else 1,
                key="reimp_formato"
            )
        with col_r2:
            ini_reimp = st.number_input("De (Unidade):", min_value=1, max_value=total_u, value=1, step=1, key="reimp_ini")
        with col_r3:
            fim_reimp = st.number_input("Até (Unidade):", min_value=ini_reimp, max_value=total_u, value=total_u, step=1, key="reimp_fim")

        if st.button("🔄 Gerar PDF para Reimpressão"):
            try:
                grupos_salvos = json.loads(registro["Grupos_JSON"]) if str(registro["Grupos_JSON"]).strip() else []
            except Exception:
                grupos_salvos = []

            unidades_reimp, _, _ = _montar_unidades(
                codigo=str(registro["Codigo"]),
                descricao=str(registro["Descricao"]),
                total_unidades=total_u,
                qtd_padrao=int(registro["Qtd_Padrao"]),
                grupos_diferentes=grupos_salvos,
                inicio=ini_reimp,
                fim=fim_reimp
            )

            pdf_reimp = gerar_pdf_etiquetas(
                cliente=str(registro["Cliente"]),
                nf=str(registro["NF"]),
                tipo_unidade=str(registro["Tipo_Unidade"]),
                tipo_descricao=str(registro["Tipo_Descricao"]),
                total_unidades=total_u,
                dados_unidades=unidades_reimp,
                formato=formato_reimp,
                tipo_quantidade=str(registro["Tipo_Quantidade"]),
            )

            nome_reimp = f"Reimpressao_{registro['Cliente']}_NF_{registro['NF']}.pdf"
            st.download_button(
                label=f"📥 Baixar PDF ({fim_reimp - ini_reimp + 1} etiquetas)",
                data=pdf_reimp,
                file_name=nome_reimp,
                mime="application/pdf",
            )