import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { compararPares } from './comparar_rmse.mjs';

const [pasta, rodada = 'piloto', pastaReferencia = pasta, metrica = 'rmse'] = process.argv.slice(2);
if (!pasta || !['piloto', 'ampliada'].includes(rodada) || !['rmse', 'mae'].includes(metrica)) {
  throw new Error('Uso: node experimentos/medir_rmse.mjs pasta_pfm [piloto|ampliada] [pasta_referencias] [rmse|mae]');
}

const largura = 64;
const altura = 48;
const canais = largura * altura * 3;
const metodos = ['sobol', 'lp', 'mmd'];
const orcamentos = [256, 1024, 4096];
const sementes = rodada === 'piloto' ? [1, 2, 3, 4] : Array.from({ length: 16 }, (_, i) => 101 + i);

function lerPFM(nome, diretorio = pasta) {
  const dados = readFileSync(join(diretorio, `${nome}.pfm`));
  let inicio = 0;
  const cabecalho = [];
  for (let i = 0; i < 3; i++) {
    const fim = dados.indexOf(10, inicio);
    if (fim < 0) throw new Error(`${nome}: cabeçalho incompleto`);
    cabecalho.push(dados.toString('ascii', inicio, fim).trim());
    inicio = fim + 1;
  }
  const [formato, dimensoes, escala] = cabecalho;
  if (formato !== 'PF' || dimensoes !== `${largura} ${altura}` ||
      !['-1.0', '1.0'].includes(escala) || dados.length - inicio !== canais * 4) {
    throw new Error(`${nome}: formato, dimensões, escala ou tamanho inválido`);
  }

  const valores = new Float64Array(canais);
  for (let i = 0; i < canais; i++) {
    const posicao = inicio + 4 * i;
    const valor = escala === '-1.0' ? dados.readFloatLE(posicao) : dados.readFloatBE(posicao);
    if (!Number.isFinite(valor) || valor < 0) {
      throw new Error(`${nome}: radiância inválida no canal ${i}`);
    }
    valores[i] = valor;
  }
  return valores;
}

function rmse(imagem, referencia) {
  let soma = 0;
  for (let i = 0; i < canais; i++) soma += (imagem[i] - referencia[i]) ** 2;
  return Math.sqrt(soma / canais);
}

function mae(imagem, referencia) {
  let soma = 0;
  for (let i = 0; i < canais; i++) soma += Math.abs(imagem[i] - referencia[i]);
  return soma / canais;
}

function media(valores) {
  return valores.reduce((soma, valor) => soma + valor, 0) / valores.length;
}

function desvioAmostral(valores) {
  const centro = media(valores);
  const soma = valores.reduce((total, valor) => total + (valor - centro) ** 2, 0);
  return Math.sqrt(soma / (valores.length - 1));
}

// As duas imagens têm o mesmo número de amostras por pixel.
const metadeA = lerPFM('referencia_a', pastaReferencia);
const metadeB = lerPFM('referencia_b', pastaReferencia);
const referencia = metadeA.map((valor, i) => (valor + metadeB[i]) / 2);
const calcularErro = metrica === 'rmse' ? rmse : mae;
const sigla = metrica.toUpperCase();
const campoA = `${metrica}ReferenciaA`;
const campoB = `${metrica}ReferenciaB`;

const resultados = orcamentos.map(spp => {
  const repeticoes = sementes.flatMap(semente => metodos.map(metodo => {
    const imagem = lerPFM(`${metodo}_${spp}_${semente}`);
    return {
      semente,
      metodo,
      [metrica]: calcularErro(imagem, referencia),
      [campoA]: calcularErro(imagem, metadeA),
      [campoB]: calcularErro(imagem, metadeB),
    };
  }));
  const sobol = repeticoes.filter(({ metodo }) => metodo === 'sobol');
  const resumo = metodos.map(metodo => {
    const medidas = repeticoes.filter(item => item.metodo === metodo);
    const erros = medidas.map(item => item[metrica]);
    const deltas = erros.map((erro, i) => erro - sobol[i][metrica]);
    return {
      metodo,
      [`media${sigla}`]: media(erros),
      [`desvioAmostral${sigla}`]: desvioAmostral(erros),
      deltaMedioSobol: media(deltas),
      [`sementesCom${sigla}MenorQueSobol`]: deltas.filter(delta => delta < 0).length,
      [`media${sigla}ReferenciaA`]: media(medidas.map(item => item[campoA])),
      [`media${sigla}ReferenciaB`]: media(medidas.map(item => item[campoB])),
    };
  });
  return { spp, resumo, repeticoes };
});

const erroEntreMetades = calcularErro(metadeA, metadeB);
const radianciaMaxima = Math.max(...referencia);
let diagnosticoReferencia = { maeEntreMetades: erroEntreMetades, radianciaMaxima };
if (metrica === 'rmse') {
  const maiorOrcamento = resultados.at(-1);
  const menorMediaNoMaiorOrcamento = Math.min(...maiorOrcamento.resumo.map(item => item.mediaRMSE));
  const ruidoEstimadoRMSE = erroEntreMetades / 2;
  const razaoRuidoErro = ruidoEstimadoRMSE / menorMediaNoMaiorOrcamento;
  const limiteRazaoRuidoErro = 0.30;
  diagnosticoReferencia = {
    rmseEntreMetades: erroEntreMetades,
    ruidoEstimadoRMSE,
    radianciaMaxima,
    razaoRuidoErro,
    limiteRazaoRuidoErro,
    atendeCriterioPiloto: razaoRuidoErro <= limiteRazaoRuidoErro,
  };
}

console.log(JSON.stringify({
  ...(metrica === 'mae' && { metrica: sigla }),
  largura,
  altura,
  referencia: {
    metodo: 'random',
    sppPorMetade: 32768,
    sementes: [1001, 2003],
    ...diagnosticoReferencia,
  },
  resultados,
  ...(rodada === 'ampliada' && { comparacaoPareada: compararPares(resultados, sementes, media, desvioAmostral, metrica) }),
}, null, 2));
