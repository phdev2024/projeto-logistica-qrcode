import streamlit as st
import database
import logic
import pandas as pd
import importlib
from datetime import datetime
import integracao
import time
import volumetria
import estilos
import math
import eventos
import ccm_etiquetas

# 1. INICIALIZAÇÃO DO BANCO E DO ESTADO
database.criar_tabelas()

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

st.set_page_config(page_title="Logcare Qrcode", page_icon="📦", layout="wide")

estilos.aplicar_estilos_customizados()

# 2. SISTEMA DE LOGIN (CARD CENTRALIZADO)
if not st.session_state.autenticado:
    col_esq, col_centro, col_dir = st.columns([1, 1.1, 1])
    with col_centro:
        st.markdown("""
        <div class="login-card">
            <h3 style="color: #306359; margin: 0; font-weight: 700;">Acesso ao Sistema Qr Code</h3>
            <p style="color: #666; font-size: 0.9rem; margin-top: 5px;">Acesso Restrito</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.form("form_login"):
            user_in = st.text_input("Usuário")
            pass_in = st.text_input("Senha", type="password")
            btn_login = st.form_submit_button("Entrar", use_container_width=True)
            
            if btn_login:
                usuarios_permitidos = {
                    "Paulo": "log123",
                    "admin": "admin",
                    "Flavia": "logflavia",
                    "Ray": "logray",
                    "Vinicius": "logvinicius",
                    "Marcia": "logmarcia"
                }
                
                if user_in in usuarios_permitidos and usuarios_permitidos[user_in] == pass_in:
                    st.session_state.autenticado = True
                    st.session_state.usuario_logado = user_in
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos")
    st.stop()

# --- CABEÇALHO EXECUTIVO PADRÃO (APENAS APÓS LOGIN) ---
estilos.renderizar_cabecalho_executivo(st.session_state.get("usuario_logado", "Paulo"))

# 3. CONFIGURAÇÃO DO MENU EXECUTIVO
ADMIN_USER = "Paulo"

opcoes_menu = [
    "🏷️ Emissão de Etiquetas",
    "🖨️ CCM e Outros Clientes",
    "🚚 Módulo de Expedição",
    "📋 Histórico & Relatórios",
    "📊 Volumetria & Paletes",
    "🎪 Eventos & MKT"
]

if st.session_state.usuario_logado == ADMIN_USER:
    opcoes_menu.append("👥 Gestão de Usuários")

aba = st.sidebar.radio("Módulos:", opcoes_menu)

st.sidebar.divider()
if st.sidebar.button("🔄 Atualizar Lista de Produtos"):
    with st.spinner("Buscando produtos atualizados na API..."):
        produtos_api = integracao.obter_produtos_unicos_api()
        
        if produtos_api:
            sucesso = database.salvar_produtos_sincronizados(produtos_api)
            if sucesso:
                st.cache_data.clear()
                st.sidebar.success(f"✅ {len(produtos_api)} produtos atualizados!")
                time.sleep(3)
                st.rerun()
            else:
                st.sidebar.error("❌ Erro ao salvar os produtos no banco.")
        else:
            st.sidebar.error("❌ Não foi possível obter dados da API.")

# --- CONTEÚDO DAS ABAS ---

if aba == "🏷️ Emissão de Etiquetas":
    st.subheader("🏷️ Emissão de Etiquetas")
    
    # 1. Carrega catálogos de medidas e produtos
    try:
        produtos_cadastrados = database.obter_lista_produtos_com_medidas()
    except Exception:
        produtos_cadastrados = pd.DataFrame(columns=['SKU', 'Nome', 'Pack_Caixa', 'Comp_m', 'Larg_m', 'Alt_m'])
    
    try:
        produtos_dict = database.obter_lista_produtos()
    except Exception:
        produtos_dict = logic.PRODUTOS

    if not produtos_dict:
        produtos_dict = logic.PRODUTOS

    # Abas com os dois modos operacionais
    aba_auto, aba_manual = st.tabs(["📂 Importação Automática (Planilha)", "✍️ Emissão Manual (Avulsa)"])

    # =========================================================================
    # MODO 1: IMPORTAÇÃO AUTOMÁTICA VIA EXCEL
    # =========================================================================
    with aba_auto:
        st.write("##### 📥 Carregar Relatório de Pedidos (.xlsx)")
        arquivo_excel = st.file_uploader("Arraste ou selecione a planilha de pedidos", type=["xlsx", "xls"], key="upload_pedidos")

        if arquivo_excel:
            try:
                df_bruto = pd.read_excel(arquivo_excel)
                df_bruto.columns = [str(c).strip() for c in df_bruto.columns]

                # Identifica as colunas do arquivo enviado
                col_ped = "numero_pedido" if "numero_pedido" in df_bruto.columns else ("Pedido" if "Pedido" in df_bruto.columns else df_bruto.columns[0])
                col_sku = "SKU"
                col_qtd = "QUANTIDADE" if "QUANTIDADE" in df_bruto.columns else "Quantidade"

                # Padronização de tipos e SKU em maiúsculo
                df_bruto[col_ped] = df_bruto[col_ped].astype(str).str.strip()
                df_bruto[col_sku] = df_bruto[col_sku].astype(str).str.strip().str.upper()
                df_bruto[col_qtd] = pd.to_numeric(df_bruto[col_qtd], errors="coerce").fillna(0).astype(int)

                # Prepara o catálogo de medidas cadastrado no banco
                df_medidas = produtos_cadastrados.copy()
                
                # Identifica qual coluna representa o PACK na base de produtos
                coluna_pack_encontrada = None
                for c in df_medidas.columns:
                    nome_limpo = str(c).strip().lower().replace(" ", "_")
                    if nome_limpo in ["pack_caixa", "pack", "qtd_pack", "pecas_caixa", "caixa"]:
                        coluna_pack_encontrada = c
                        break

                if not df_medidas.empty and coluna_pack_encontrada:
                    df_medidas["SKU_CHAVE"] = df_medidas["SKU"].astype(str).str.strip().str.upper()
                    
                    # Converte valores do pack tratando vírgulas e espaços
                    df_medidas["Pack_Tratado"] = (
                        df_medidas[coluna_pack_encontrada]
                        .astype(str)
                        .str.replace(" ", "", regex=False)
                        .str.replace(",", ".", regex=False)
                    )
                    df_medidas["Pack_Tratado"] = pd.to_numeric(df_medidas["Pack_Tratado"], errors="coerce").fillna(1)
                    df_medidas["Pack_Tratado"] = df_medidas["Pack_Tratado"].apply(lambda x: 1 if x <= 0 else int(x))
                else:
                    df_medidas = pd.DataFrame(columns=["SKU_CHAVE", "Pack_Tratado", "Nome"])

                # Cruza pelo SKU padronizado em maiúsculo
                df_processado = pd.merge(
                    df_bruto, 
                    df_medidas[["SKU_CHAVE", "Pack_Tratado", "Nome"]], 
                    left_on=col_sku, 
                    right_on="SKU_CHAVE", 
                    how="left"
                )
                
                # Se não encontrar no catálogo, assume 1
                df_processado["Pack_Caixa"] = df_processado["Pack_Tratado"].fillna(1).astype(int)
                
                # Busca descrição: tenta do catálogo de medidas, depois do dicionário de produtos
                df_processado["Nome"] = df_processado.apply(
                    lambda r: r["Nome"] if pd.notna(r["Nome"]) and str(r["Nome"]).strip() != "" 
                    else produtos_dict.get(r[col_sku], "Descrição não cadastrada"), axis=1
                )

                # Cálculo de etiquetas: math.ceil(Quantidade / Pack)
                df_processado["Qtd_Etiquetas"] = df_processado.apply(
                    lambda r: math.ceil(r[col_qtd] / r["Pack_Caixa"]), axis=1
                )

                pedidos_unicos = sorted(list(df_processado[col_ped].unique()))

                col_sel1, col_sel2 = st.columns([2, 1])
                with col_sel1:
                    pedido_escolhido = st.selectbox("Selecione o Pedido para Emissão:", pedidos_unicos)

                df_pedido = df_processado[df_processado[col_ped] == pedido_escolhido]

                estabelecimento = str(df_pedido["Estabelecimento"].iloc[0]) if "Estabelecimento" in df_pedido.columns else "N/A"
                uf_destino = str(df_pedido["UF"].iloc[0]) if "UF" in df_pedido.columns else "N/A"
                cidade_destino = str(df_pedido["CIDADE"].iloc[0]) if "CIDADE" in df_pedido.columns else "N/A"
                total_pecas = int(df_pedido[col_qtd].sum())
                total_etiquetas = int(df_pedido["Qtd_Etiquetas"].sum())

                with col_sel2:
                    st.metric("Total de Volumes (Etiquetas)", f"{total_etiquetas} vol")

                st.info(f"📍 **Destino:** {estabelecimento} | **Cidade/UF:** {cidade_destino}/{uf_destino} | **Total de Peças:** {total_pecas}")

                # Tabela de conferência
                st.dataframe(
                    df_pedido[[col_sku, "Nome", col_qtd, "Pack_Caixa", "Qtd_Etiquetas"]].rename(columns={
                        col_sku: "SKU",
                        col_qtd: "Qtd Peças",
                        "Pack_Caixa": "Pack Padrão",
                        "Qtd_Etiquetas": "Etiquetas a Imprimir"
                    }),
                    use_container_width=True
                )

                if st.button("🚀 Gerar Lote de Etiquetas do Pedido", type="primary"):
                    with st.spinner("Processando numerações sequenciais e registrando lote..."):
                        dados_para_planilha = []
                        dados_para_pdf = []
                        data_atual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

                        # Dicionário de controle de sequencial em memória (evita duplicidades)
                        ultimos_nums_memoria = {}

                        for _, linha_item in df_pedido.iterrows():
                            sku_item = str(linha_item[col_sku]).strip()
                            nome_item = str(linha_item["Nome"])
                            qtd_etq_item = int(linha_item["Qtd_Etiquetas"])

                            prefixo = logic.extrair_prefixo(sku_item)
                            
                            if prefixo not in ultimos_nums_memoria:
                                ultimos_nums_memoria[prefixo] = database.buscar_ultimo_num(prefixo)

                            for _ in range(qtd_etq_item):
                                ultimos_nums_memoria[prefixo] += 1
                                novo_cod = f"{prefixo}{str(ultimos_nums_memoria[prefixo]).zfill(10)}"
                                
                                dados_para_planilha.append([
                                    novo_cod, sku_item, pedido_escolhido, data_atual,
                                    "Pendente", st.session_state.usuario_logado, ""
                                ])
                                dados_para_pdf.append((novo_cod, sku_item, nome_item, pedido_escolhido))

                        # Salva o lote de etiquetas na aba 'etiquetas'
                        sucesso_etq = database.salvar_lote_etiquetas(dados_para_planilha)

                        # Salva o resumo na aba 'Pedidos'
                        dados_resumo = [
                            pedido_escolhido, estabelecimento, uf_destino, cidade_destino,
                            total_pecas, total_etiquetas, data_atual, st.session_state.usuario_logado
                        ]
                        database.salvar_resumo_pedido(dados_resumo)

                        if sucesso_etq:
                            pdf_bytes = logic.gerar_pdf_lote(dados_para_pdf)
                            st.success(f"✅ Pedido {pedido_escolhido}: {total_etiquetas} etiquetas geradas com sucesso!")
                            st.download_button(
                                "📥 Baixar Etiquetas do Pedido (PDF)", 
                                pdf_bytes, 
                                f"pedido_{pedido_escolhido}.pdf", 
                                "application/pdf"
                            )
                        else:
                            st.error("Erro ao gravar dados na planilha. Tente novamente.")

            except Exception as err:
                st.error(f"Erro ao processar o arquivo: {err}")

    # =========================================================================
    # MODO 2: EMISSÃO MANUAL (AVULSA)
    # =========================================================================
    with aba_manual:
        st.write("##### ✍️ Emissão Manual de Etiquetas")
        col_sel_m, col_v1_m = st.columns([2, 1])
        with col_sel_m:
            sku_sel_m = st.selectbox("Selecione o SKU", list(produtos_dict.keys()), key="manual_sku")
            desc_m = produtos_dict.get(sku_sel_m, "Sem descrição")
            st.info(f"Produto: {desc_m}")

        col1_m, col2_m = st.columns([2, 1])
        with col1_m:
            pedido_m = st.text_input("Número do Pedido", key="manual_ped")
        with col2_m:
            qtd_m = st.number_input("Quantidade de Etiquetas", min_value=1, value=1, key="manual_qtd")

        if st.button("Gerar Lote Manual"):
            if not pedido_m:
                st.warning("Informe o número do pedido!")
            else:
                with st.spinner("Processando lote e salvando no Google Sheets..."):
                    prefixo_m = logic.extrair_prefixo(sku_sel_m)
                    ultimo_m = database.buscar_ultimo_num(prefixo_m)
                    
                    dados_para_planilha_m = []
                    dados_para_pdf_m = []
                    data_atual_m = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

                    for i in range(1, int(qtd_m) + 1):
                        novo_cod_m = f"{prefixo_m}{str(ultimo_m + i).zfill(10)}"
                        dados_para_planilha_m.append([
                            novo_cod_m, sku_sel_m, pedido_m, data_atual_m,
                            "Pendente", st.session_state.usuario_logado, ""
                        ])
                        dados_para_pdf_m.append((novo_cod_m, sku_sel_m, desc_m, pedido_m))

                    sucesso_m = database.salvar_lote_etiquetas(dados_para_planilha_m)
                    if sucesso_m:
                        pdf_bytes_m = logic.gerar_pdf_lote(dados_para_pdf_m)
                        st.success(f"✅ Lote de {qtd_m} etiquetas gerado com sucesso!")
                        st.download_button(
                            "📥 Baixar Etiquetas (PDF)", 
                            pdf_bytes_m, 
                            f"pedido_{pedido_m}.pdf", 
                            "application/pdf"
                        )
                    else:
                        st.error("Erro ao salvar no banco de dados. Tente novamente.")

elif aba == "🚚 Módulo de Expedição":
    st.subheader("🚚 Módulo de Expedição")
    cod_lido = st.text_input("Bipe o QR Code aqui")
    if cod_lido:
        res = database.atualizar_status_expedicao(cod_lido, st.session_state.usuario_logado)
        st.info(res)

elif aba == "🖨️ CCM e Outros Clientes":
    ccm_etiquetas.renderizar_tela_ccm(database, st.session_state.get("usuario_logado", "Operador"))

elif aba == "📋 Histórico & Relatórios":
    st.subheader("📋 Histórico & Relatórios")
    
    try:
        produtos_cadastrados = database.obter_lista_produtos()
    except Exception:
        produtos_cadastrados = logic.PRODUTOS
        
    if not produtos_cadastrados:
        produtos_cadastrados = logic.PRODUTOS

    dados = database.listar_etiquetas()
    if dados:
        df = pd.DataFrame(dados, columns=["QR Code", "SKU", "Pedido", "Data", "Status", "Criado Por", "Expedido Por"])
        st.dataframe(df, use_container_width=True)
        
        st.divider()
        st.subheader("📋 Checklist de Conferência")
        pedidos_disp = sorted([str(p) for p in df['Pedido'].unique() if p is not None])
        ped_sel = st.selectbox("Escolha o Pedido:", pedidos_disp)
        
        if st.button("Gerar PDF de Checklist"):
            itens_ped = database.buscar_etiquetas_por_pedido(ped_sel)
            if itens_ped:
                dados_conf = []
                for it in itens_ped:
                    c, s, stt = it
                    d = produtos_cadastrados.get(s, "Descrição não encontrada")
                    dados_conf.append((c, s, d))
                pdf_check = logic.gerar_relatorio_conferencia(ped_sel, dados_conf)
                st.download_button(f"📥 Baixar Checklist {ped_sel}", pdf_check, f"check_{ped_sel}.pdf", "application/pdf")

        st.divider()
        st.subheader("🖨️ Reimpressão de Etiquetas")
        
        aba_reimprimir = st.tabs(["Por Pedido (Lote)", "Por Código Único (Individual)"])
        
        with aba_reimprimir[0]:
            ped_reimprimir = st.selectbox("Selecione o Pedido:", pedidos_disp, key="re_ped")
            if st.button("Gerar PDF do Pedido"):
                itens = database.buscar_etiquetas_por_pedido(ped_reimprimir)
                if itens:
                    dados_lote = [(it[0], it[1], produtos_cadastrados.get(it[1], "N/A"), ped_reimprimir) for it in itens]
                    pdf = logic.gerar_pdf_lote(dados_lote)
                    st.download_button(f"📥 Baixar Lote {ped_reimprimir}", pdf, f"lote_{ped_reimprimir}.pdf")

        with aba_reimprimir[1]:
            cod_individual = st.text_input("Digite o Código do QR Code (ex: LOG0000000001)")
            if st.button("Gerar Etiqueta Individual"):
                if cod_individual:
                    match = [d for d in dados if d[0] == cod_individual]
                    if match:
                        q, s, p, dt, stt, u1, u2 = match[0]
                        desc = produtos_cadastrados.get(s, "Produto não encontrado")
                        pdf_uni = logic.gerar_pdf_lote([(q, s, desc, p)])
                        st.success(f"✅ Etiqueta {q} localizada!")
                        st.download_button(f"📥 Baixar Etiqueta {q}", pdf_uni, f"etiqueta_{q}.pdf")
                    else:
                        st.error("Código não encontrado no banco de dados.")
                else:
                    st.warning("Digite um código válido.")

elif aba == "👥 Gestão de Usuários":
    st.subheader("👥 Gestão de Acessos (Admin)")
    st.success(f"Você está logado como ADMINISTRADOR: {st.session_state.usuario_logado}")
    
    usuarios_credenciais = {
        "Paulo": "log123", "admin": "admin", "Flavia": "logflavia", 
        "Ray": "logray", "Vinicius": "logvinicius",
        "Marcia": "logmarcia"
    }
    df_usuarios = pd.DataFrame(list(usuarios_credenciais.items()), columns=["Usuário", "Senha"])
    st.table(df_usuarios)

elif aba == "📊 Volumetria & Paletes":
    volumetria.renderizar_tela_volumetria(database, integracao)

elif aba == "🎪 Eventos & MKT":
    eventos.renderizar_tela_eventos()