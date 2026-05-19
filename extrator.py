import fitz  # PyMuPDF
import os
import re
import glob
from pathlib import Path
import tkinter as tk
from tkinter import filedialog


def limpa_nome(nome_bruto):
    nome_limpo = re.sub(r"[^A-Za-zÀ-ÿ0-9\s]", "", nome_bruto)
    return re.sub(r"\s+", "_", nome_limpo.strip())


def extrair_fotos_pdf(pdf_path, diretorio_saida):
    nome_arquivo_pdf = Path(pdf_path).stem
    doc = fitz.open(pdf_path)
    padrao_aluno = re.compile(r"(\d{5,12})\s*-\s*([A-ZÀ-Ÿa-zà-ÿ\s]+)")
    total_extraido = 0

    for numero_pagina in range(len(doc)):
        pagina = doc[numero_pagina]
        blocos_texto = pagina.get_text("blocks")
        imagens_brutas = pagina.get_images(full=True)

        fotos_estudantes = []
        for img in imagens_brutas:
            xref = img[0]
            rects = pagina.get_image_rects(xref)
            if not rects:
                continue
            rect = rects[0]
            largura, altura = rect.x1 - rect.x0, rect.y1 - rect.y0
            if rect.y0 < 80 or largura < 30 or altura < 30 or largura > 250:
                continue
            fotos_estudantes.append({"xref": xref, "rect": rect})

        info_alunos = []
        for bloco in blocos_texto:
            if bloco[6] == 0:
                texto_limpo = bloco[4].replace("\n", " ").strip()
                for match in padrao_aluno.finditer(texto_limpo):
                    info_alunos.append(
                        {
                            "matricula": match.group(1),
                            "nome": match.group(2).strip(),
                            "bbox": fitz.Rect(bloco[:4]),
                        }
                    )

        for foto in fotos_estudantes:
            foto_cx = (foto["rect"].x0 + foto["rect"].x1) / 2
            foto_base_y = foto["rect"].y1
            aluno_match, menor_distancia = None, float("inf")

            for aluno in info_alunos:
                if (aluno["bbox"].x0 - 50) <= foto_cx <= (aluno["bbox"].x1 + 50):
                    distancia_y = aluno["bbox"].y0 - foto_base_y
                    if -30 <= distancia_y <= 120 and distancia_y < menor_distancia:
                        menor_distancia = distancia_y
                        aluno_match = aluno

            if aluno_match:
                try:
                    base_image = doc.extract_image(foto["xref"])
                    nome_final = limpa_nome(aluno_match["nome"])
                    nome_arquivo = f"{nome_final}_{nome_arquivo_pdf}_{aluno_match['matricula']}.{base_image['ext']}"

                    with open(os.path.join(diretorio_saida, nome_arquivo), "wb") as f:
                        f.write(base_image["image"])
                    total_extraido += 1
                except Exception:
                    pass

    doc.close()
    print(f"  [OK] {total_extraido} fotos extraídas de {nome_arquivo_pdf}.pdf")


def selecionar_pasta(titulo):
    root = tk.Tk()
    root.withdraw()  # Oculta a janela principal do tkinter
    root.attributes("-topmost", True)  # Força a janela a abrir por cima das outras
    pasta = filedialog.askdirectory(title=titulo)
    return pasta


if __name__ == "__main__":
    print("=" * 50)
    print("   EXTRATOR DE FOTOS - SIGE PPDT")
    print("   Desenvolvido por: Anderson Freitas")
    print("   Contato: andfreitas.art@gmail.com")
    print("=" * 50)

    pasta_entrada = selecionar_pasta("Selecione a pasta onde estão os arquivos PDF")
    if not pasta_entrada:
        print("\nOperação cancelada. Nenhuma pasta de origem selecionada.")
        input("\nPressione ENTER para sair...")
        exit()

    pasta_saida = selecionar_pasta("Selecione a pasta onde as fotos devem ser SALVAS")
    if not pasta_saida:
        print("\nOperação cancelada. Nenhuma pasta de destino selecionada.")
        input("\nPressione ENTER para sair...")
        exit()

    arquivos_pdf = glob.glob(os.path.join(pasta_entrada, "*.pdf"))

    if not arquivos_pdf:
        print(f"\nNenhum arquivo PDF encontrado em: {pasta_entrada}")
    else:
        print(f"\nIniciando processamento de {len(arquivos_pdf)} arquivo(s)...\n")
        for pdf in arquivos_pdf:
            extrair_fotos_pdf(pdf, pasta_saida)

        print("\n" + "=" * 50)
        print("🎉 PROCESSAMENTO CONCLUÍDO COM SUCESSO!")
        print("=" * 50)

    input("\nPressione ENTER para encerrar o programa...")
