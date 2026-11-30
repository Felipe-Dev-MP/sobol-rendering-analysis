# Sobol 2D, LP e MMD na amostragem da câmera do smallpt

Projeto de Computação Gráfica do IFNMG, Campus Montes Claros, 2026/2.

Investigamos se LP e MMD reduzem o erro de renderização em relação a Sobol 2D com o mesmo número de amostras por pixel. Os três métodos foram integrados ao smallpt. A comparação altera apenas o padrão das duas coordenadas que orientam o raio inicial da câmera. A cena, o filtro e a regra de sementes do transporte são comuns aos três métodos.

[Artigo completo em PDF](artigo/artigo.pdf) · [Fonte em LaTeX](artigo/artigo.tex)

## Como foi feita a comparação

Usamos uma cena de 64 × 48 pixels com 256, 1024 e 4096 amostras por pixel. O piloto teve quatro sementes por condição. A rodada ampliada teve 16 sementes novas, de 101 a 116, e gerou 144 imagens. Em cada orçamento, a mesma semente foi usada para Sobol, LP e MMD, permitindo comparar os métodos aos pares.

A referência é a média de duas renderizações do modo `random`, cada uma com 32 768 amostras por pixel e uma semente distinta. Calculamos o RMSE e o MAE sobre os canais RGB lineares dos PFM. O RMSE é a métrica principal. O MAE, que dá menos peso a erros extremos, foi calculado sobre as mesmas imagens como análise complementar.

## Resultados

O erro médio dos três métodos caiu aproximadamente à metade a cada quadruplicação do número de amostras, na faixa estudada. A rodada ampliada apresentou os seguintes menores erros médios:

| Amostras por pixel | Menor RMSE médio | Menor MAE médio |
| ---: | :--- | :--- |
| 256 | LP | MMD |
| 1024 | LP | Sobol |
| 4096 | LP | LP |

Nenhuma variante demonstrou redução de pelo menos 1% no RMSE frente a Sobol. MMD apresentou equivalência prática a 1024 amostras por pixel, pois seu intervalo ficou dentro da margem de ±1% com a referência combinada e com cada metade separadamente. A 256 e 4096 amostras por pixel, os resultados de RMSE ficaram inconclusivos para essa margem.

No MAE, o maior ganho médio pareado foi de MMD a 256 amostras por pixel, com redução de 0,525% frente a Sobol. Seu intervalo simultâneo de 95% foi de −0,047% a +1,097%. Todos os intervalos de ganho em MAE incluíram zero. As conclusões se limitam à amostragem da câmera na cena e na resolução testadas.

- [RMSE do piloto](resultados/piloto/medicoes.json)
- [RMSE da rodada ampliada](resultados/rodada_ampliada/medicoes.json)
- [MAE da rodada ampliada](resultados/rodada_ampliada/medicoes_mae.json)

## Reproduzir as medições a partir dos PFM

Na raiz do repositório, use Bash com `node` e `unzip` disponíveis. Os comandos extraem os [PFM do piloto e da referência](resultados/piloto/pfm.zip) e os [PFM da rodada ampliada](resultados/rodada_ampliada/pfm.zip) em uma nova pasta e imprimem os três relatórios em JSON.

```bash
dados=$(mktemp -d ./reproducao.XXXXXX)
unzip -q resultados/piloto/pfm.zip -d "$dados/piloto"
unzip -q resultados/rodada_ampliada/pfm.zip -d "$dados/rodada"

node experimentos/medir_rmse.mjs "$dados/piloto"
node experimentos/medir_rmse.mjs "$dados/rodada" ampliada "$dados/piloto"
node experimentos/medir_rmse.mjs "$dados/rodada" ampliada "$dados/piloto" mae
```

Os relatórios incluem os erros por semente. Os relatórios da rodada ampliada também registram os ganhos pareados e os intervalos calculados com a referência combinada e com cada metade.

## Verificar o renderizador e refazer as imagens

No Windows, os testes foram executados no terminal **MSYS2 MSYS**, com `g++`. A partir da raiz, este comando verifica se os 64 pontos brutos de Sobol, LP e MMD coincidem com os arquivos do suplemento, na mesma ordem e antes do deslocamento digital.

```bash
g++ -std=gnu++17 -O2 renderizador/verificar_amostragem.cpp -o verificar.exe
./verificar.exe
```

Para gerar novamente as imagens, use o script de renderização. O primeiro comando cria o piloto e as duas metades da referência. O segundo cria as 144 imagens da rodada ampliada. Use as pastas geradas nos comandos de análise da seção anterior.

```bash
dados=$(mktemp -d ./reproducao.XXXXXX)
bash experimentos/renderizar_piloto.sh "$dados/piloto"
bash experimentos/renderizar_piloto.sh "$dados/rodada" ampliada
```

A extensão `.pfm` salva RGB linear sem recorte nem correção gama. A saída `.ppm` é usada para inspeção visual. A [montagem do teste de integração](resultados/integracao_256spp.png) mostra Sobol, LP e MMD, da esquerda para a direita, a 320 × 240 pixels e 256 amostras por pixel.

## Compilar o artigo

Para compilar o artigo, use XeLaTeX e BibTeX. Com `latexmk` disponível, execute na raiz:

```bash
(cd artigo && latexmk -xelatex artigo.tex)
```

As figuras e tabelas já estão em `artigo/figuras/`. Para regenerá-las a partir dos dados arquivados, use Python com Pillow e ReportLab:

```bash
python artigo/gerar_figuras.py
```

## Origem do código

O renderizador é uma adaptação do [smallpt de Kevin Beason](https://www.kevinbeason.com/smallpt/). Os geradores vêm do [artigo e suplemento de Abdalla G. M. Ahmed, EGSR 2024](https://diglib.eg.org/items/57f2cdeb-69d9-434e-8cf8-37b63e7e69d9). A contribuição deste projeto é integrar os padrões à amostragem da câmera e comparar o erro sob um protocolo comum.
