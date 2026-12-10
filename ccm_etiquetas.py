import streamlit as st
from servicos.pdf_etiquetas import gerar_pdf_etiquetas


def renderizar_tela_ccm():
    st.subheader("🖨️ Emissão de Etiquetas — CCM e Outros Clientes")
    st.caption("Geração de identificação de Paletes e Gaiolas em formato A4 ou Térmica (10 x 15 cm).")

    # --- BLOCO 1: IDENTIFICAÇÃO DA CARGA E FORMATO ---
    col1, col2, col3 = st.columns([2, 1.5, 1.5])
    with col1:
        cliente = st.text_input("Cliente", value="CCM", placeholder="Ex: CCM, Cliente X...")
    with col2:
        nf = st.text_input("Número da NF", placeholder="Ex: 123456")
    with col3:
        formato = st.selectbox("Formato da Impressão", ["A4", "10 x 15 cm"])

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
            inicio = st.number_input(
                "Número inicial",
                min_value=1,
                max_value=total_unidades,
                value=1,
                step=1,
            )
        with col_i2:
            fim = st.number_input(
                "Número final",
                min_value=inicio,
                max_value=total_unidades,
                value=total_unidades,
                step=1,
            )

    st.divider()

    # --- BLOCO 2: DADOS DO PRODUTO E QUANTIDADES ---
    st.markdown("##### 📦 Dados Comuns e Quantidades por Unidade")

    col_p1, col_p2, col_p3 = st.columns([1.5, 1.5, 2])
    with col_p1:
        codigo = st.text_input("Código / SKU", placeholder="Ex: LK0247G")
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

    # --- BLOCO 3: EXCEÇÕES / GRUPOS DIFERENTES ---
    tem_diferentes = st.checkbox(
        f"Existem {tipo_unidade.lower()}s com quantidade diferente?"
    )

    grupos_diferentes = []

    if tem_diferentes:
        total_grupos = st.number_input(
            "Quantos grupos com quantidades diferentes existem?",
            min_value=1,
            step=1,
            value=1,
            key="ccm_total_grupos",
            help=f"Um grupo reúne unidades que têm a mesma quantidade de {tipo_quantidade.lower()}.",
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

            grupos_diferentes.append({
                "unidades": quantidade_unidades,
                "quantidade": quantidade_grupo,
            })

    st.divider()

    # --- BLOCO 4: VALIDAÇÃO E PRÉ-VISUALIZAÇÃO DA DISTRIBUIÇÃO ---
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
        erros.append(f"A soma das unidades nos grupos diferentes ({total_diferentes}) não pode ultrapassar o total de {total_unidades} {tipo_unidade.lower()}s.")

    if erros:
        st.warning("⚠️ **Preencha os campos obrigatórios para liberar a emissão:**")
        for erro in erros:
            st.write(f"- {erro}")
        return

    # Distribuição das numerações
    total_padrao = total_unidades - total_diferentes
    proximo_numero = total_padrao + 1

    for grupo in grupos_diferentes:
        grupo["inicio"] = proximo_numero
        grupo["fim"] = proximo_numero + grupo["unidades"] - 1
        proximo_numero = grupo["fim"] + 1

    # Card de Resumo Visual para Conferência do Operador
    col_res1, col_res2 = st.columns([2, 1])
    with col_res1:
        st.info(
            f"📋 **Resumo da Distribuição:**\n\n"
            + (f"• **Unidades 01 a {total_padrao:02d}:** {quantidade_padrao} {tipo_quantidade.lower()} por {tipo_unidade.lower()}\n\n" if total_padrao > 0 else "")
            + "\n\n".join([
                f"• **Unidades {g['inicio']:02d} a {g['fim']:02d}:** {g['quantidade']} {tipo_quantidade.lower()} por {tipo_unidade.lower()}"
                for g in grupos_diferentes
            ])
        )
    with col_res2:
        quantidade_etiquetas = fim - inicio + 1
        st.metric(
            label=f"Etiquetas ({formato})",
            value=f"{quantidade_etiquetas} un",
            delta=f"Seq: {inicio:02d}/{total_unidades:02d} até {fim:02d}/{total_unidades:02d}"
        )

    # Monta a lista final do intervalo escolhido
    dados_unidades = []
    for numero in range(inicio, fim + 1):
        volumes = quantidade_padrao
        for grupo in grupos_diferentes:
            if grupo["inicio"] <= numero <= grupo["fim"]:
                volumes = grupo["quantidade"]
                break

        dados_unidades.append({
            "numero": numero,
            "codigo": codigo,
            "descricao": descricao,
            "volumes": volumes,
        })

    # Botão explícito de geração (evita recarregar PDF a cada letra digitada)
    if st.button("🚀 Gerar PDF de Etiquetas", type="primary"):
        with st.spinner("Gerando arquivo PDF..."):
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
            nome_arquivo = f"Etiquetas_{cliente.strip().replace(' ', '_')}_NF_{nf.strip()}.pdf"
            st.success(f"✅ Arquivo **{nome_arquivo}** pronto para impressão!")
            st.download_button(
                label="📥 Baixar PDF para Impressão",
                data=arquivo_pdf,
                file_name=nome_arquivo,
                mime="application/pdf",
            )