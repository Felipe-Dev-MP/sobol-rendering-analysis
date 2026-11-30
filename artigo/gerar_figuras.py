"""Gera as figuras e linhas das tabelas do artigo com os dados arquivados."""

import json
import math
import struct
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


ARTIGO = Path(__file__).resolve().parent
RESULTADOS = ARTIGO.parent / 'resultados'
SAIDA = ARTIGO / 'figuras'
SAIDA.mkdir(exist_ok=True)
METODOS = ('sobol', 'lp', 'mmd')
CORES = dict(sobol='#26394B', lp='#126B87', mmd='#9D481B')
TEXTO = '#192A39'
GRADE = '#CFD8DD'
CLARO = '#EDF2F4'


def dados(pasta, nome='medicoes.json'):
    return json.loads((RESULTADOS / pasta / nome).read_text(encoding='utf-8'))


def decimal(valor, casas, sinal=False):
    fmt = f'{"+" if sinal else ""}.{casas}f'
    return format(valor, fmt).replace('.', '{,}')


def texto(pdf, x, y, frase, *, tamanho=9, alinhamento='left', cor=TEXTO, negrito=False):
    pdf.setFillColor(HexColor(cor))
    pdf.setFont('Helvetica-Bold' if negrito else 'Helvetica', tamanho)
    desenho = {'left': pdf.drawString, 'center': pdf.drawCentredString, 'right': pdf.drawRightString}
    desenho[alinhamento](x, y, frase)


def arquivo(nome, largura, altura):
    return canvas.Canvas(str(SAIDA / f'{nome}.pdf'), pagesize=(largura, altura), invariant=True)


def linha(pdf, x1, y1, x2, y2, cor=GRADE, espessura=0.7):
    pdf.setStrokeColor(HexColor(cor))
    pdf.setLineWidth(espessura)
    pdf.line(x1, y1, x2, y2)


def marcador(pdf, metodo, x, y, *, r=3, preenchido=True):
    pdf.setFillColor(HexColor(CORES[metodo]))
    pdf.setStrokeColor(HexColor(CORES[metodo]))
    if metodo == 'sobol':
        pdf.circle(x, y, r, fill=preenchido, stroke=not preenchido)
    elif metodo == 'lp':
        pdf.rect(x-r, y-r, 2*r, 2*r, fill=preenchido, stroke=not preenchido)
    else:
        p = pdf.beginPath()
        p.moveTo(x, y+r)
        p.lineTo(x+r, y)
        p.lineTo(x, y-r)
        p.lineTo(x-r, y)
        p.close()
        pdf.drawPath(p, fill=preenchido, stroke=not preenchido)


def figura_pontos():
    pdf = arquivo('pontos', 492, 170)
    for i, (metodo, nome) in enumerate(zip(METODOS, ('i2x2y', 'lp', 'mmd'))):
        linhas = (RESULTADOS / f'{nome}.txt').read_text().splitlines()
        assert int(linhas[0]) == len(linhas) - 1 == 64
        x0, y0, tamanho = 23 + 163*i, 25, 120
        pdf.setFillColor(HexColor(CLARO))
        pdf.rect(x0, y0, tamanho, tamanho, stroke=0, fill=1)
        for n in range(5):
            d = n*tamanho/4
            linha(pdf, x0+d, y0, x0+d, y0+tamanho)
            linha(pdf, x0, y0+d, x0+tamanho, y0+d)
        texto(pdf, x0+tamanho/2, 156, metodo.upper() if metodo != 'sobol' else 'Sobol 2D',
              alinhamento='center', negrito=True)
        texto(pdf, x0, 12, '0', alinhamento='center')
        texto(pdf, x0+tamanho, 12, '1', alinhamento='center')
        texto(pdf, x0-9, y0, '0', alinhamento='center')
        texto(pdf, x0-9, y0+tamanho-3, '1', alinhamento='center')
        pdf.setFillColor(HexColor(CORES[metodo]))
        for par in linhas[1:]:
            u, v = map(float, par.split())
            pdf.circle(x0+u*tamanho, y0+v*tamanho, 1.68, stroke=0, fill=1)
    pdf.save()


def ler_pfm(arquivo_zip, nome):
    tipo, dimensoes, escala, corpo = arquivo_zip.read(nome+'.pfm').split(b'\n', 3)
    assert tipo == b'PF' and dimensoes == b'64 48' and escala in (b'1.0', b'-1.0')
    sinal = '<' if escala == b'-1.0' else '>'
    return struct.unpack(f'{sinal}{64*48*3}f', corpo)


def figura_cena():
    with ZipFile(RESULTADOS/'piloto/pfm.zip') as piloto, ZipFile(RESULTADOS/'rodada_ampliada/pfm.zip') as rodada:
        a, b = (ler_pfm(piloto, f'referencia_{s}') for s in ('a', 'b'))
        referencia = tuple((x+y)/2 for x, y in zip(a, b))
        amostras = [ler_pfm(rodada, f'{m}_256_101') for m in METODOS]
    pdf = arquivo('cena', 492, 108)
    for i, (nome, valores) in enumerate(zip(('Referência', 'Sobol', 'LP', 'MMD'), [referencia]+amostras)):
        rgb = bytes(round(255*min(1., max(0., v))**(1/2.2)) for v in valores)
        imagem = Image.frombytes('RGB', (64, 48), rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        imagem = imagem.resize((256, 192), resample=Image.Resampling.NEAREST)
        pixels = BytesIO()
        imagem.save(pixels, format='PNG')
        pixels.seek(0)
        x = i*124 + 1
        pdf.drawImage(ImageReader(pixels), x, 19, width=118, height=88.5)
        texto(pdf, x+59, 5, nome, alinhamento='center', negrito=True)
    pdf.save()


def figura_convergencia(rmse, mae):
    pdf = arquivo('convergencia', 492, 174)
    y0, y1 = 37, 143

    def altura(valor):
        return y0 + (y1-y0)*(math.log2(valor/.01)/3)

    for j, (sigla, resultado) in enumerate((('RMSE', rmse), ('MAE', mae))):
        x0, fim = 43+246*j, 232+246*j
        xs = [x0+18, (x0+fim)/2, fim-18]
        texto(pdf, (x0+fim)/2, 155, sigla+' médio', alinhamento='center', negrito=True)
        for erro in (.01, .02, .04, .08):
            y = altura(erro)
            linha(pdf, x0, y, fim, y)
            texto(pdf, x0-7, y-3, f'{erro:.2f}'.replace('.', ','), alinhamento='right', tamanho=8)
        for x, spp in zip(xs, (256, 1024, 4096)):
            texto(pdf, x, 23, str(spp), alinhamento='center', tamanho=8)
        for i, metodo in enumerate(METODOS):
            ys = [altura(g['resumo'][i]['media'+sigla]) for g in resultado['resultados']]
            pdf.setDash(3, 2) if metodo != 'sobol' else pdf.setDash()
            for a,b in zip(range(2), range(1, 3)):
                linha(pdf, xs[a], ys[a], xs[b], ys[b], CORES[metodo], 1)
            pdf.setDash()
            for x,y in zip(xs, ys):
                marcador(pdf, metodo, x, y, r=3.7-i*0.8, preenchido=False)
    for i, metodo in enumerate(METODOS):
        x = 163+i*70
        marcador(pdf, metodo, x, 8)
        texto(pdf, x+8, 5, 'Sobol' if i == 0 else metodo.upper(), tamanho=8)
    pdf.save()


def figura_intervalos(rmse, mae):
    pdf = arquivo('intervalos', 492, 188)
    for j, (sigla, resultado) in enumerate((('RMSE', rmse), ('MAE', mae))):
        x0, fim = (60, 260) if j == 0 else (280, 481)
        pos = lambda v: x0+(v+1.5)*(fim-x0)/3.0
        if sigla == 'RMSE':
            pdf.setFillColor(HexColor('#E7F1EE'))
            pdf.rect(pos(-1), 27, pos(1)-pos(-1), 131, stroke=0, fill=1)
        for v in (-1, -.5, 0, .5, 1):
            linha(pdf, pos(v), 27, pos(v), 158, TEXTO if v == 0 else GRADE)
            texto(pdf, pos(v), 15, f'{v:g}'.replace('.', ','), alinhamento='center', tamanho=8)
        texto(pdf, (x0+fim)/2, 172, sigla, alinhamento='center', negrito=True)
        texto(pdf, (x0+fim)/2, 1, 'Redução frente a Sobol (%)', alinhamento='center', tamanho=8)
        for i, comparacao in enumerate(resultado['comparacaoPareada']['comparacoes']):
            y = 146-i*21
            metodo = comparacao['metodo']
            c = comparacao['referenciaCombinada']
            a, b = map(pos, c['intervaloPercentual'])
            cor = CORES[metodo]
            linha(pdf, a, y, b, y, cor, 1.4)
            linha(pdf, a, y-3, a, y+3, cor, 1.1)
            linha(pdf, b, y-3, b, y+3, cor, 1.1)
            marcador(pdf, metodo, pos(c['ganhoMedioPercentual']), y)
            if j == 0:
                texto(pdf, x0-7, y-3, f'{comparacao["spp"]}  {metodo.upper()}', alinhamento='right', tamanho=8.5)
    pdf.save()


def linhas_tex(nome, linhas):
    (SAIDA / f'{nome}.tex').write_text(''.join(' & '.join(linha) + r' \\' + '\n' for linha in linhas),
                                      encoding='utf-8')


def tabelas(piloto, rmse, mae):
    def medias(resultado, sigla):
        for grupo in resultado['resultados']:
            yield [str(grupo['spp'])] + [
                '$'+decimal(r['media'+sigla], 6)+r'\,\pm\,'+decimal(r['desvioAmostral'+sigla], 6)+'$'
                for r in grupo['resumo']
            ]
    linhas_tex('tabela_piloto', medias(piloto, 'RMSE'))
    linhas_tex('tabela_rmse', medias(rmse, 'RMSE'))
    linhas_tex('tabela_mae', medias(mae, 'MAE'))
    for nome, fonte in (('rmse',rmse), ('mae',mae)):
        linhas = []
        for c in fonte['comparacaoPareada']['comparacoes']:
            principal = c['referenciaCombinada']
            limite = '$[' + r';\,'.join(decimal(v, 3, True) for v in principal['intervaloPercentual']) + ']$'
            linhas.append([str(c['spp']), c['metodo'].upper(), '$'+decimal(principal['ganhoMedioPercentual'], 3, True)+'$',
                           limite, f'{principal["sementesComGanho"]}/16'])
        linhas_tex('pares_'+nome, linhas)

        por_orcamento = {
            grupo['spp']: {(r['semente'], r['metodo']): r[nome] for r in grupo['repeticoes']}
            for grupo in fonte['resultados']
        }
        sementes = fonte['comparacaoPareada']['sementes']
        linhas = []
        for semente in sementes:
            ganhos = []
            for repeticoes in por_orcamento.values():
                sobol = repeticoes[semente, 'sobol']
                for variante in ('lp', 'mmd'):
                    ganho = 100 * (sobol - repeticoes[semente, variante]) / sobol
                    ganhos.append('$' + decimal(ganho, 3, True) + '$')
            linhas.append([str(semente)] + ganhos)
        linhas_tex('sementes_'+nome, linhas)

    linhas = []
    for r, m in zip(rmse['comparacaoPareada']['comparacoes'], mae['comparacaoPareada']['comparacoes']):
        assert (r['spp'], r['metodo']) == (m['spp'], m['metodo'])
        intervalos = []
        for c in (r, m):
            for metade in ('referenciaA', 'referenciaB'):
                limites = c[metade]['intervaloPercentual']
                intervalos.append('$[' + r';\,'.join(decimal(v, 3, True) for v in limites) + ']$')
        linhas.append([str(r['spp']), r['metodo'].upper()] + intervalos)
    linhas_tex('sensibilidade', linhas)


if __name__ == '__main__':
    piloto = dados('piloto')
    rmse = dados('rodada_ampliada')
    mae = dados('rodada_ampliada', 'medicoes_mae.json')
    figura_pontos()
    figura_cena()
    figura_convergencia(rmse, mae)
    figura_intervalos(rmse, mae)
    tabelas(piloto, rmse, mae)
