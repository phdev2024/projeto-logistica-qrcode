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
    Gera PDF em Retrato (em pé) tanto para Zebra 10x5 cm (5 cm largura x 10 cm altura)
    quanto para A4, em 100% preto puro para máxima nitidez térmica.
    """
    arquivo_pdf = BytesIO()
    data_emissao = datetime.now().strftime("%d/%m/%Y %H:%M")

    if formato == "10 x 5 cm":
        # Posição RETRATO (em pé): 5 cm de largura por 10 cm de altura
        largura, altura = (5 * cm, 10 * cm)  # ~141.7 pt x ~283.4 pt
        pdf = canvas.Canvas(arquivo_pdf, pagesize=(largura, altura))

        margem = 6
        box_w = largura - (margem * 2)   # ~129.7 pt
        box_h = altura - (margem * 2)    # ~271.4 pt

        for unidade in dados_unidades:
            pdf.setStrokeColor(colors.black)
            pdf.setFillColor(colors.black)

            # 1. Moldura externa
            pdf.setLineWidth(1.2)
            pdf.roundRect(margem, margem, box_w, box_h, radius=4, stroke=1, fill=0)

            # 2. Cabeçalho no topo
            y_cab = altura - margem - 11
            pdf.setFont("Helvetica-Bold", 7)
            pdf.drawString(margem + 5, y_cab, "LOGCARE")
            pdf.setFont("Helvetica-Bold", 6)
            pdf.drawRightString(largura - margem - 5, y_cab, data_emissao)

            y_l1 = y_cab - 4
            pdf.setLineWidth(0.8)
            pdf.line(margem, y_l1, largura - margem, y_l1)

            # 3. Bloco CLIENTE
            y_cli = y_l1 - 10
            pdf.setFont("Helvetica-Bold", 6.5)
            pdf.drawString(margem + 5, y_cli, "CLIENTE:")
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(margem + 5, y_cli - 15, cliente.strip().upper()[:14])

            y_l2 = y_cli - 21
            pdf.line(margem, y_l2, largura - margem, y_l2)

            # 4. Bloco NOTA FISCAL
            y_nf = y_l2 - 10
            pdf.setFont("Helvetica-Bold", 6.5)
            pdf.drawString(margem + 5, y_nf, "NOTA FISCAL:")
            pdf.setFont("Helvetica-Bold", 17)
            pdf.drawString(margem + 5, y_nf - 18, f"NF: {nf.strip()}")

            y_l3 = y_nf - 24
            pdf.line(margem, y_l3, largura - margem, y_l3)

            # 5. Bloco CÓDIGO / SKU
            y_cod = y_l3 - 10
            pdf.setFont("Helvetica-Bold", 6.5)
            pdf.drawString(margem + 5, y_cod, "CÓDIGO / SKU:")
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawString(margem + 5, y_cod - 14, unidade["codigo"].strip().upper()[:16])

            # 6. Bloco DESCRIÇÃO / TAMANHO (se preenchido)
            if unidade["descricao"].strip():
                y_l4 = y_cod - 20
                pdf.line(margem, y_l4, largura - margem, y_l4)

                y_desc = y_l4 - 10
                pdf.setFont("Helvetica-Bold", 6.5)
                pdf.drawString(margem + 5, y_desc, f"{tipo_descricao.upper()}:")
                pdf.setFont("Helvetica-Bold", 12)
                pdf.drawString(margem + 5, y_desc - 14, unidade["descricao"].strip().upper()[:16])

            # 7. Rodapé com 2 Caixas Lado a Lado (PALETE e VOLUMES)
            altura_rodape = 58
            y_rodape = margem + 5
            gap = 4
            largura_col = (box_w - 10 - gap) / 2

            x_esq = margem + 5
            x_dir = x_esq + largura_col + gap

            # Caixa Esquerda: PALETE / GAIOLA
            pdf.setLineWidth(1.0)
            pdf.roundRect(x_esq, y_rodape, largura_col, altura_rodape, radius=3, stroke=1, fill=0)
            centro_esq = x_esq + (largura_col / 2)
            pdf.setFont("Helvetica-Bold", 7)
            pdf.drawCentredString(centro_esq, y_rodape + altura_rodape - 12, tipo_unidade.upper())
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawCentredString(centro_esq, y_rodape + 16, f"{unidade['numero']:02d}/{total_unidades:02d}")

            # Caixa Direita: VOLUMES / FARDOS
            pdf.roundRect(x_dir, y_rodape, largura_col, altura_rodape, radius=3, stroke=1, fill=0)
            centro_dir = x_dir + (largura_col / 2)
            pdf.setFont("Helvetica-Bold", 7)
            pdf.drawCentredString(centro_dir, y_rodape + altura_rodape - 12, tipo_quantidade.upper())
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawCentredString(centro_dir, y_rodape + 16, str(unidade["volumes"]))

            pdf.showPage()

    else:
        # Formato A4 completo (Retrato)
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