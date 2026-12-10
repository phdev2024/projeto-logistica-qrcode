from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def gerar_pdf_etiquetas(
    cliente,
    nf,
    tipo_unidade,
    tipo_descricao,
    total_unidades,
    dados_unidades,
    formato,
    tipo_quantidade,
):
    """
    Gera PDF em 10 x 5 cm (layout horizontal para Zebra ZT231) ou A4 (folha inteira),
    em 100% preto puro para nitidez térmica.
    """
    arquivo_pdf = BytesIO()
    data_emissao = datetime.now().strftime("%d/%m/%Y %H:%M")

    if formato == "10 x 5 cm":
        largura, altura = (10 * cm, 5 * cm)  # ~283.4 pt x ~141.7 pt
        pdf = canvas.Canvas(arquivo_pdf, pagesize=(largura, altura))

        margem = 6
        box_w = largura - (margem * 2)
        box_h = altura - (margem * 2)

        for unidade in dados_unidades:
            pdf.setStrokeColor(colors.black)
            pdf.setFillColor(colors.black)

            # 1. Moldura externa
            pdf.setLineWidth(1.2)
            pdf.roundRect(margem, margem, box_w, box_h, radius=4, stroke=1, fill=0)

            # 2. Cabeçalho fino no topo
            y_cab = altura - margem - 11
            pdf.setFont("Helvetica-Bold", 7.5)
            pdf.drawString(margem + 6, y_cab, "LOGCARE LOGÍSTICA")
            pdf.setFont("Helvetica-Bold", 6.5)
            pdf.drawRightString(largura - margem - 6, y_cab, f"EMISSÃO: {data_emissao}")

            y_linha_cab = y_cab - 4
            pdf.setLineWidth(0.8)
            pdf.line(margem, y_linha_cab, largura - margem, y_linha_cab)

            # 3. Divisão vertical: Coluna Esquerda (Dados) | Coluna Direita (Caixas Destaque)
            x_divisoria = margem + (box_w * 0.62)
            pdf.line(x_divisoria, margem, x_divisoria, y_linha_cab)

            # --- COLUNA ESQUERDA (Cliente, NF, Código, Tamanho) ---
            x_esq = margem + 6
            y_atual = y_linha_cab - 11

            # Cliente
            pdf.setFont("Helvetica-Bold", 6.5)
            pdf.drawString(x_esq, y_atual, "CLIENTE:")
            pdf.setFont("Helvetica-Bold", 13)
            pdf.drawString(x_esq + 34, y_atual - 1, cliente.strip().upper()[:16])

            # Nota Fiscal
            y_atual -= 22
            pdf.setFont("Helvetica-Bold", 7)
            pdf.drawString(x_esq, y_atual, "NF:")
            pdf.setFont("Helvetica-Bold", 17)
            pdf.drawString(x_esq + 16, y_atual - 2, nf.strip())

            # Código / SKU
            y_atual -= 22
            pdf.setFont("Helvetica-Bold", 6.5)
            pdf.drawString(x_esq, y_atual, "CÓD:")
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawString(x_esq + 20, y_atual - 1, unidade["codigo"].strip().upper()[:18])

            # Descrição / Tamanho (se houver)
            if unidade["descricao"].strip():
                y_atual -= 19
                pdf.setFont("Helvetica-Bold", 6.5)
                pdf.drawString(x_esq, y_atual, f"{tipo_descricao.upper()[:4]}:")
                pdf.setFont("Helvetica-Bold", 11)
                pdf.drawString(x_esq + 22, y_atual - 1, unidade["descricao"].strip().upper()[:18])

            # --- COLUNA DIREITA (2 Quadros Empilhados: PALETE e VOLUMES) ---
            largura_dir = (largura - margem) - x_divisoria
            centro_dir = x_divisoria + (largura_dir / 2)
            y_meio_dir = margem + ((y_linha_cab - margem) / 2)

            # Linha horizontal dividindo os dois quadros da direita
            pdf.line(x_divisoria, y_meio_dir, largura - margem, y_meio_dir)

            # Quadro Superior Direito: PALETE / GAIOLA
            pdf.setFont("Helvetica-Bold", 7.5)
            pdf.drawCentredString(centro_dir, y_linha_cab - 12, tipo_unidade.upper())
            pdf.setFont("Helvetica-Bold", 20)
            pdf.drawCentredString(
                centro_dir,
                y_meio_dir + 10,
                f"{unidade['numero']:02d}/{total_unidades:02d}"
            )

            # Quadro Inferior Direito: VOLUMES / FARDOS
            pdf.setFont("Helvetica-Bold", 7.5)
            pdf.drawCentredString(centro_dir, y_meio_dir - 12, tipo_quantidade.upper())
            pdf.setFont("Helvetica-Bold", 20)
            pdf.drawCentredString(
                centro_dir,
                margem + 10,
                str(unidade["volumes"])
            )

            pdf.showPage()

    else:
        # Formato A4 completo (para impressão em folha sulfite na Pantum)
        largura, altura = A4
        pdf = canvas.Canvas(arquivo_pdf, pagesize=A4)
        margem_x, margem_y = 34, 42
        largura_box = largura - (margem_x * 2)
        altura_box = altura - (margem_y * 2)

        for unidade in dados_unidades:
            pdf.setStrokeColor(colors.black)
            pdf.setFillColor(colors.black)

            pdf.setLineWidth(2.5)
            pdf.roundRect(margem_x, margem_y, largura_box, altura_box, radius=10, stroke=1, fill=0)

            y_cab = altura - margem_y - 30
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawString(margem_x + 18, y_cab, "LOGCARE LOGÍSTICA")
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawRightString(largura - margem_x - 18, y_cab + 2, f"EMISSÃO: {data_emissao}")

            y_l1 = y_cab - 14
            pdf.setLineWidth(1.5)
            pdf.line(margem_x, y_l1, largura - margem_x, y_l1)

            y_cli = y_l1 - 26
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(margem_x + 18, y_cli, "CLIENTE:")
            pdf.setFont("Helvetica-Bold", 38)
            pdf.drawString(margem_x + 18, y_cli - 40, cliente.strip().upper())

            y_l2 = y_cli - 56
            pdf.line(margem_x, y_l2, largura - margem_x, y_l2)

            y_nf = y_l2 - 26
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(margem_x + 18, y_nf, "NOTA FISCAL:")
            pdf.setFont("Helvetica-Bold", 44)
            pdf.drawString(margem_x + 18, y_nf - 46, f"NF: {nf.strip()}")

            y_l3 = y_nf - 64
            pdf.line(margem_x, y_l3, largura - margem_x, y_l3)

            y_cod = y_l3 - 26
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(margem_x + 18, y_cod, "CÓDIGO / SKU:")
            pdf.setFont("Helvetica-Bold", 34)
            pdf.drawString(margem_x + 18, y_cod - 38, unidade["codigo"].strip().upper())

            if unidade["descricao"].strip():
                y_l4 = y_cod - 56
                pdf.line(margem_x, y_l4, largura - margem_x, y_l4)
                y_desc = y_l4 - 26
                pdf.setFont("Helvetica-Bold", 14)
                pdf.drawString(margem_x + 18, y_desc, f"{tipo_descricao.upper()}:")
                pdf.setFont("Helvetica-Bold", 32)
                pdf.drawString(margem_x + 18, y_desc - 38, unidade["descricao"].strip().upper())

            altura_rodape = 180
            y_rodape = margem_y + 22
            gap = 14
            largura_col = (largura_box - 36 - gap) / 2
            x_esq = margem_x + 18
            x_dir = x_esq + largura_col + gap

            pdf.setLineWidth(2.2)
            pdf.roundRect(x_esq, y_rodape, largura_col, altura_rodape, radius=8, stroke=1, fill=0)
            centro_esq = x_esq + (largura_col / 2)
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawCentredString(centro_esq, y_rodape + altura_rodape - 32, tipo_unidade.upper())
            pdf.setFont("Helvetica-Bold", 56)
            pdf.drawCentredString(centro_esq, y_rodape + 48, f"{unidade['numero']:02d}/{total_unidades:02d}")

            pdf.roundRect(x_dir, y_rodape, largura_col, altura_rodape, radius=8, stroke=1, fill=0)
            centro_dir = x_dir + (largura_col / 2)
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawCentredString(centro_dir, y_rodape + altura_rodape - 32, tipo_quantidade.upper())
            pdf.setFont("Helvetica-Bold", 56)
            pdf.drawCentredString(centro_dir, y_rodape + 48, str(unidade["volumes"]))

            pdf.showPage()

    pdf.save()
    return arquivo_pdf.getvalue()