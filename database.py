import os
import sqlite3
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import streamlit as st
import pandas as pd

# =====================================================================
# 1. CONFIGURAÇÕES GERAIS
# =====================================================================
NOME_ARQUIVO_JSON = "credenciais.json" 
NOME_PLANILHA = "DB_Qrcode"  # Banco oficial no Google Drive da empresa

# Nome do arquivo local que será gerado apenas na sua máquina de testes
BANCO_LOCAL_SQLITE = "banco_teste.db"

# Escopo padrão exigido pelo Google para acessar planilhas e drive
SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]

# =====================================================================
# 2. SISTEMA INTELIGENTE DE CONEXÃO
# =====================================================================
def conectar_google(nome_aba="etiquetas"):
    """
    Tenta realizar a conexão com a API do Google Sheets de duas formas:
    1º Pelas Secrets do Streamlit Cloud (Configuração de produção na nuvem)
    2º Pelo arquivo 'credenciais.json' local (Configuração de produção na sua máquina)
    Permite passar opcionalmente qual aba queremos abrir (padrão é 'etiquetas').
    """
    client = None
    
    # Método A: Tentando ler as Secrets do Streamlit (Modo Nuvem)
    if "gcp_service_account" in st.secrets:
        creds_dict = dict(st.secrets["gcp_service_account"])
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, SCOPE)
        client = gspread.authorize(creds)

    # Método B: Tentando ler o arquivo JSON local
    elif os.path.exists(NOME_ARQUIVO_JSON):
        creds = ServiceAccountCredentials.from_json_keyfile_name(NOME_ARQUIVO_JSON, SCOPE)
        client = gspread.authorize(creds)
    
    if client:
        # Tenta abrir a planilha e depois a aba selecionada
        planilha = client.open(NOME_PLANILHA)
        try:
            return planilha.worksheet(nome_aba)
        except gspread.exceptions.WorksheetNotFound:
            # Se a aba não existir, nós criamos ela automaticamente!
            if nome_aba == "Produtos":
                return planilha.add_worksheet(title="Produtos", rows="1000", cols="6")
            elif nome_aba == "Pedidos":
                nova_aba = planilha.add_worksheet(title="Pedidos", rows="1000", cols="8")
                nova_aba.append_row(["Pedido", "Destino", "UF", "Cidade", "Qtd_Pecas", "Total_Etiquetas", "Data_Emissao", "Usuario"])
                return nova_aba
            elif nome_aba == "Etiquetas_CCM":
                nova_aba = planilha.add_worksheet(title="Etiquetas_CCM", rows="1000", cols="12")
                nova_aba.append_row([
                    "Data_Emissao", "Cliente", "NF", "Codigo", "Tipo_Descricao",
                    "Descricao", "Tipo_Unidade", "Total_Unidades", "Tipo_Quantidade",
                    "Qtd_Padrao", "Grupos_JSON", "Formato_Usuario"
                ])
                return nova_aba
            raise
            
    # Se não houver nenhum dos dois, dispara um erro
    raise FileNotFoundError("Nenhuma credencial do Google (JSON ou Secrets) foi encontrada.")


def conectar_sqlite():
    """
    Conecta ao banco SQLite local 'banco_teste.db'.
    Garante também que as tabelas necessárias sejam criadas localmente.
    """
    conn = sqlite3.connect(BANCO_LOCAL_SQLITE)
    cursor = conn.cursor()
    
    # Criamos a tabela de etiquetas usando exatamente as mesmas colunas da planilha do Google
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS etiquetas (
            qrcode TEXT PRIMARY KEY,
            sku TEXT,
            pedido TEXT,
            data_criacao TEXT,
            status TEXT,
            user_criacao TEXT,
            user_expedicao TEXT
        )
    """)
    
    # Tabela local de produtos para guardar a sincronização da API
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produtos_api (
            sku TEXT PRIMARY KEY,
            nome TEXT NOT NULL
        )
    """)

    # Tabela local de contingência para etiquetas CCM
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS etiquetas_ccm (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_emissao TEXT,
            cliente TEXT,
            nf TEXT,
            codigo TEXT,
            tipo_descricao TEXT,
            descricao TEXT,
            tipo_unidade TEXT,
            total_unidades INTEGER,
            tipo_quantidade TEXT,
            qtd_padrao INTEGER,
            grupos_json TEXT,
            formato_usuario TEXT
        )
    """)
    
    conn.commit()
    return conn

# =====================================================================
# 3. FUNÇÕES COMPATÍVEIS COM O APP.PY
# =====================================================================

def criar_tabelas():
    """
    Chamada na inicialização do 'app.py'.
    Valida a conexão com o Google e garante que a tabela SQLite esteja pronta.
    """
    try:
        conectar_google()
        print("✅ Conectado com sucesso ao Google Sheets oficial!")
    except Exception as e:
        print(f"⚠️ Conexão com Google Sheets falhou ({e}). Inicializando banco SQLite de testes local.")
        conectar_sqlite().close()


def salvar_lote_etiquetas(lista_de_linhas):
    """
    Recebe uma lista de linhas (listas) e insere todas de uma vez.
    """
    try:
        sheet = conectar_google()
        sheet.append_rows(lista_de_linhas)
        return True
    except Exception as e:
        print(f"⚠️ Falha de rede ao salvar lote ({e}). Salvando dados no banco de testes local...")
        try:
            conn = conectar_sqlite()
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT OR REPLACE INTO etiquetas (qrcode, sku, pedido, data_criacao, status, user_criacao, user_expedicao)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, lista_de_linhas)
            conn.commit()
            conn.close()
            return True
        except Exception as err:
            st.error(f"Erro crítico ao salvar dados localmente no SQLite: {err}")
            return False


def salvar_etiqueta(qrcode, sku, pedido, usuario):
    """
    Salva uma etiqueta de forma individual (mantida por compatibilidade no app).
    """
    data_criacao = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    linha = [qrcode, sku, pedido, data_criacao, "Pendente", usuario, ""]
    
    try:
        sheet = conectar_google()
        sheet.append_row(linha)
    except Exception as e:
        print(f"⚠️ Salvando etiqueta única localmente devido a: {e}")
        conn = conectar_sqlite()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO etiquetas (qrcode, sku, pedido, data_criacao, status, user_criacao, user_expedicao)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, linha)
        conn.commit()
        conn.close()


def buscar_ultimo_num(prefixo):
    """
    Vasculha as etiquetas existentes com o mesmo prefixo para descobrir qual o maior número sequencial.
    """
    dados = []
    try:
        sheet = conectar_google()
        dados_sheets = sheet.get_all_records()
        dados = dados_sheets
    except Exception as e:
        print(f"⚠️ Buscando último número do banco SQLite devido a: {e}")
        conn = conectar_sqlite()
        cursor = conn.cursor()
        cursor.execute("SELECT qrcode FROM etiquetas")
        dados = [{"qrcode": r[0]} for r in cursor.fetchall()]
        conn.close()

    if not dados:
        return 0
    
    numeros = []
    for linha in dados:
        qr = str(linha.get('qrcode', ''))
        if qr.startswith(prefixo):
            num = ''.join(filter(str.isdigit, qr))
            if num: 
                numeros.append(int(num))
    
    return max(numeros) if numeros else 0


def atualizar_status_expedicao(qrcode, usuario):
    """
    Muda o status do QR code lido para 'Expedido' e insere o usuário que bipou.
    """
    try:
        sheet = conectar_google()
        celula = sheet.find(qrcode)
        if celula:
            sheet.update_cell(celula.row, 5, "Expedido")
            sheet.update_cell(celula.row, 7, usuario)
            return f"✅ Item {qrcode} expedido por {usuario}! (Salvo na Planilha Oficial)"
        return "❌ Erro: Código não encontrado na planilha oficial."
    except Exception as e:
        print(f"⚠️ Modificando status no SQLite devido a erro de conexão: {e}")
        conn = conectar_sqlite()
        cursor = conn.cursor()
        
        cursor.execute("SELECT 1 FROM etiquetas WHERE qrcode = ?", (qrcode,))
        if cursor.fetchone():
            cursor.execute("""
                UPDATE etiquetas 
                SET status = 'Expedido', user_expedicao = ? 
                WHERE qrcode = ?
            """, (usuario, qrcode))
            conn.commit()
            conn.close()
            return f"✅ Item {qrcode} expedido por {usuario}! (Salvo no Banco de Teste Local)"
        conn.close()
        return "❌ Erro: Código não encontrado no banco de testes local."


def listar_etiquetas():
    """
    Retorna todas as etiquetas cadastradas.
    """
    try:
        sheet = conectar_google()
        dados = sheet.get_all_records()
        lista_formatada = []
        for d in dados:
            lista_formatada.append((
                d.get('qrcode'), d.get('sku'), d.get('pedido'), 
                d.get('data_criacao'), d.get('status'), 
                d.get('user_criacao'), d.get('user_expedicao')
            ))
        return lista_formatada
    except Exception as e:
        print(f"⚠️ Listando etiquetas a partir do SQLite local devido a: {e}")
        conn = conectar_sqlite()
        cursor = conn.cursor()
        cursor.execute("SELECT qrcode, sku, pedido, data_criacao, status, user_criacao, user_expedicao FROM etiquetas")
        dados_sqlite = cursor.fetchall()
        conn.close()
        return dados_sqlite


def buscar_etiquetas_por_pedido(pedido):
    """
    Filtra todas as etiquetas associadas a um número de pedido específico.
    """
    try:
        sheet = conectar_google()
        dados = sheet.get_all_records()
        return [(d['qrcode'], d['sku'], d['status']) for d in dados if str(d['pedido']) == str(pedido)]
    except Exception as e:
        print(f"⚠️ Buscando pedido '{pedido}' no SQLite devido a: {e}")
        conn = conectar_sqlite()
        cursor = conn.cursor()
        cursor.execute("SELECT qrcode, sku, status FROM etiquetas WHERE pedido = ?", (str(pedido),))
        dados_sqlite = cursor.fetchall()
        conn.close()
        return dados_sqlite


# =====================================================================
# 4. NOVAS FUNÇÕES PARA GESTÃO DE PRODUTOS SINCRONIZADOS DA API
# =====================================================================

def salvar_produtos_sincronizados(produtos_dict):
    """
    Sincroniza produtos novos da API preservando 100% das medidas manuais e casas decimais.
    """
    try:
        aba = conectar_google(nome_aba="Produtos")
        dados_brutos = aba.get_all_values()
        
        df_novos = pd.DataFrame([
            {"SKU": str(k).strip(), "Nome": str(v).strip()} 
            for k, v in produtos_dict.items()
        ])

        if len(dados_brutos) > 1:
            cabecalho = [str(c).strip() for c in dados_brutos[0]]
            linhas = dados_brutos[1:]
            df_existente = pd.DataFrame(linhas, columns=cabecalho)
            
            df_existente["SKU"] = df_existente["SKU"].astype(str).str.strip()
            
            for col in ["Comp_m", "Larg_m", "Alt_m", "Pack_Caixa"]:
                if col not in df_existente.columns:
                    df_existente[col] = ""

            colunas_medidas = ["SKU", "Comp_m", "Larg_m", "Alt_m", "Pack_Caixa"]
            df_apenas_medidas = df_existente[[c for c in colunas_medidas if c in df_existente.columns]]

            df_final = pd.merge(df_novos, df_apenas_medidas, on="SKU", how="left")
            
            skus_na_api = set(df_novos["SKU"])
            df_nao_api = df_existente[~df_existente["SKU"].isin(skus_na_api)]
            if not df_nao_api.empty:
                df_final = pd.concat([df_final, df_nao_api], ignore_index=True)
        else:
            df_final = df_novos
            for col in ["Comp_m", "Larg_m", "Alt_m", "Pack_Caixa"]:
                df_final[col] = ""

        df_final = df_final.fillna("")

        lista_para_gravar = [df_final.columns.values.tolist()] + df_final.values.tolist()
        aba.clear()
        aba.update("A1", lista_para_gravar)
        print("✅ Produtos sincronizados mantendo as medidas e casas decimais!")
        return True

    except Exception as e:
        print(f"⚠️ Erro ao sincronizar produtos: {e}")
        return False


@st.cache_data(ttl=600)
def obter_lista_produtos():
    """
    Busca os produtos cadastrados no Google Sheets ou no SQLite local.
    Retorna um dicionário { SKU: Nome } para abastecer o dropdown do app.py.
    """
    try:
        aba = conectar_google(nome_aba="Produtos")
        dados = aba.get_all_values()
        
        produtos = {}
        for linha in dados[1:]:
            if len(linha) >= 2:
                sku, nome = linha[0].strip(), linha[1].strip()
                if sku and nome:
                    produtos[sku] = nome
        return produtos
        
    except Exception as e:
        print(f"⚠️ Lendo produtos do banco SQLite local devido a: {e}")
        produtos = {}
        try:
            conn = sqlite3.connect(BANCO_LOCAL_SQLITE)
            cursor = conn.cursor()
            cursor.execute("SELECT sku, nome FROM produtos_api")
            for sku, nome in cursor.fetchall():
                produtos[sku] = nome
            conn.close()
        except Exception as err:
            print(f"Erro ao ler tabela produtos_api local: {err}")
        return produtos


def obter_lista_produtos_com_medidas():
    """
    Lê a planilha preservando texto cru e converte vírgula para ponto decimal sem arredondar.
    """
    colunas_padrao = ['SKU', 'Nome', 'Pack_Caixa', 'Comp_m', 'Larg_m', 'Alt_m']
    try:
        aba = conectar_google(nome_aba="Produtos")
        dados_brutos = aba.get_all_values()
        
        if len(dados_brutos) <= 1:
            return pd.DataFrame(columns=colunas_padrao)
            
        cabecalho = [str(c).strip() for c in dados_brutos[0]]
        linhas = dados_brutos[1:]
        
        df = pd.DataFrame(linhas, columns=cabecalho)
        
        for col in colunas_padrao:
            if col not in df.columns:
                df[col] = "0.0"

        for col_num in ['Comp_m', 'Larg_m', 'Alt_m', 'Pack_Caixa']:
            df[col_num] = (
                df[col_num]
                .astype(str)
                .str.replace(" ", "", regex=False)
                .str.replace(",", ".", regex=False)
            )
            df[col_num] = pd.to_numeric(df[col_num], errors="coerce").fillna(0.0)

        df['SKU'] = df['SKU'].astype(str).str.strip()
        return df
        
    except Exception as e:
        print(f"⚠️ Erro ao obter medidas: {e}")
        return pd.DataFrame(columns=colunas_padrao)


def obter_cadastro_bases():
    """
    Lê a aba 'Bases' na planilha oficial do Google Sheets.
    Retorna um dicionário formato { "1": "Matriz - Jandira", "2": "Filial - SP" }.
    """
    try:
        aba = conectar_google(nome_aba="Bases")
        dados = aba.get_all_values()
        
        bases = {}
        if len(dados) > 1:
            for linha in dados[1:]:
                if len(linha) >= 2:
                    id_b = str(linha[0]).strip()
                    nome_b = str(linha[1]).strip()
                    if id_b and nome_b:
                        bases[id_b] = nome_b
        return bases
    except Exception as e:
        print(f"⚠️ Erro ao ler aba Bases no Sheets: {e}")
        return {}


def salvar_resumo_pedido(dados_pedido):
    """
    Grava o resumo gerencial de um pedido processado na aba 'Pedidos'.
    Formato: [Pedido, Destino, UF, Cidade, Qtd_Pecas, Total_Etiquetas, Data_Emissao, Usuario]
    """
    try:
        aba = conectar_google(nome_aba="Pedidos")
        registros = aba.get_all_values()
        
        if not registros:
            aba.append_row(["Pedido", "Destino", "UF", "Cidade", "Qtd_Pecas", "Total_Etiquetas", "Data_Emissao", "Usuario"])
            
        aba.append_row(dados_pedido)
        print(f"✅ Resumo do pedido {dados_pedido[0]} salvo com sucesso na aba Pedidos!")
        return True
    except Exception as e:
        print(f"⚠️ Erro ao salvar resumo do pedido no Google Sheets: {e}")
        return False


# =====================================================================
# 5. FUNÇÕES PARA HISTÓRICO E REIMPRESSÃO (CCM E OUTROS CLIENTES)
# =====================================================================

def salvar_lote_ccm(dados_linha):
    """
    Grava 1 linha de resumo do lote emitido na aba 'Etiquetas_CCM' (Google Sheets ou SQLite).
    """
    try:
        aba = conectar_google(nome_aba="Etiquetas_CCM")
        registros = aba.get_all_values()
        if not registros:
            aba.append_row([
                "Data_Emissao", "Cliente", "NF", "Codigo", "Tipo_Descricao",
                "Descricao", "Tipo_Unidade", "Total_Unidades", "Tipo_Quantidade",
                "Qtd_Padrao", "Grupos_JSON", "Formato_Usuario"
            ])
        aba.append_row(dados_linha)
        return True
    except Exception as e:
        print(f"⚠️ Salvando lote CCM no SQLite local devido a: {e}")
        try:
            conn = conectar_sqlite()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO etiquetas_ccm (
                    data_emissao, cliente, nf, codigo, tipo_descricao,
                    descricao, tipo_unidade, total_unidades, tipo_quantidade,
                    qtd_padrao, grupos_json, formato_usuario
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, dados_linha)
            conn.commit()
            conn.close()
            return True
        except Exception as err:
            print(f"Erro crítico ao salvar lote CCM no SQLite: {err}")
            return False


def listar_lotes_ccm():
    """
    Retorna o histórico de emissões CCM para consulta e reimpressão.
    """
    colunas = [
        "Data_Emissao", "Cliente", "NF", "Codigo", "Tipo_Descricao",
        "Descricao", "Tipo_Unidade", "Total_Unidades", "Tipo_Quantidade",
        "Qtd_Padrao", "Grupos_JSON", "Formato_Usuario"
    ]
    try:
        aba = conectar_google(nome_aba="Etiquetas_CCM")
        dados = aba.get_all_values()
        if len(dados) <= 1:
            return pd.DataFrame(columns=colunas)
        return pd.DataFrame(dados[1:], columns=colunas)
    except Exception as e:
        print(f"⚠️ Lendo histórico CCM do SQLite local devido a: {e}")
        try:
            conn = conectar_sqlite()
            df = pd.read_sql_query("""
                SELECT data_emissao AS Data_Emissao, cliente AS Cliente, nf AS NF,
                       codigo AS Codigo, tipo_descricao AS Tipo_Descricao,
                       descricao AS Descricao, tipo_unidade AS Tipo_Unidade,
                       total_unidades AS Total_Unidades, tipo_quantidade AS Tipo_Quantidade,
                       qtd_padrao AS Qtd_Padrao, grupos_json AS Grupos_JSON,
                       formato_usuario AS Formato_Usuario
                FROM etiquetas_ccm ORDER BY id DESC
            """, conn)
            conn.close()
            return df
        except Exception:
            return pd.DataFrame(columns=colunas)