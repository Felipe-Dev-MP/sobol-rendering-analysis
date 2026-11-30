// Com a transformação t = sqrt(gl) * tan(θ), a densidade t é
// proporcional a cos(θ)^(gl-1). Integração de Simpson da função par.
function integrarTeta(limite, gl) {
  const passos = 4096;
  const h = limite / passos;
  let soma = 1 + Math.cos(limite) ** (gl - 1);
  for (let i = 1; i < passos; i++) {
    soma += (i % 2 ? 4 : 2) * Math.cos(i * h) ** (gl - 1);
  }
  return h * soma / 3;
}

function quantilT(probabilidade, gl) {
  let inferior = 0;
  let superior = Math.PI / 2;
  const integral = integrarTeta(superior, gl);
  const alvo = (2 * probabilidade - 1) * integral;
  for (let passo = 0; passo < 48; passo++) {
    const meio = (inferior + superior) / 2;
    if (integrarTeta(meio, gl) < alvo) inferior = meio;
    else superior = meio;
  }
  return Math.sqrt(gl) * Math.tan((inferior + superior) / 2);
}

function classificar(inferior, superior, margem) {
  if (inferior > margem) return 'ganho relevante';
  if (superior < -margem) return 'perda relevante';
  if (inferior >= -margem && superior <= margem) return 'equivalência prática';
  return 'inconclusivo';
}

export function compararPares(resultados, sementes, media, desvioAmostral, metrica = 'rmse') {
  const margemPercentual = metrica === 'rmse' ? 1 : null;
  const confiancaFamiliar = 0.95;
  const variantes = ['lp', 'mmd'];
  const totalComparacoes = resultados.length * variantes.length;
  const gl = sementes.length - 1;
  const quantil = quantilT(1 - (1 - confiancaFamiliar) / (2 * totalComparacoes), gl);

  const comparacoes = resultados.flatMap(({ spp, repeticoes }) => {
    const porMetodo = new Map(['sobol', ...variantes].map(metodo => [
      metodo, new Map(repeticoes.filter(r => r.metodo === metodo).map(r => [r.semente, r])),
    ]));
    return variantes.map(metodo => {
      function medir(campo) {
        const ganhos = sementes.map(semente => {
          const sobol = porMetodo.get('sobol').get(semente)[campo];
          const variante = porMetodo.get(metodo).get(semente)[campo];
          if (!(sobol > 0)) throw new Error(`${metrica.toUpperCase()} Sobol deve ser positivo: ${spp} spp, semente ${semente}`);
          return 100 * (sobol - variante) / sobol;
        });
        const ganhoMedioPercentual = media(ganhos);
        const largura = quantil * desvioAmostral(ganhos) / Math.sqrt(ganhos.length);
        const inferior = ganhoMedioPercentual - largura;
        const superior = ganhoMedioPercentual + largura;
        return {
          ganhoMedioPercentual,
          intervaloPercentual: [inferior, superior],
          ...(margemPercentual !== null && { classificacao: classificar(inferior, superior, margemPercentual) }),
          sementesComGanho: ganhos.filter(ganho => ganho > 0).length,
        };
      }

      return {
        spp,
        metodo,
        referenciaCombinada: medir(metrica),
        referenciaA: medir(`${metrica}ReferenciaA`),
        referenciaB: medir(`${metrica}ReferenciaB`),
      };
    });
  });

  return {
    sementes,
    ...(margemPercentual !== null && { margemPercentual }),
    confiancaFamiliar, totalComparacoes, gl, quantil, comparacoes,
  };
}
