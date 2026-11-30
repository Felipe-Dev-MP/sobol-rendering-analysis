#include "amostragem.h"

#include <cstdio>
#include <fstream>

int main() {
    using amostragem::Metodo;
    const struct {
        Metodo metodo;
        const char *arquivo;
    } casos[] = {
        {Metodo::Sobol, "resultados/i2x2y.txt"},
        {Metodo::LP, "resultados/lp.txt"},
        {Metodo::MMD, "resultados/mmd.txt"},
    };
    constexpr int m = 6;
    constexpr int quantidade = 1 << m;
    constexpr double escala = 4294967296.0;

    for (const auto &caso : casos) {
        std::ifstream entrada(caso.arquivo);
        int total;
        if (!(entrada >> total) || total != quantidade) {
            std::fprintf(stderr, "%s: esperados %d pontos\n", caso.arquivo, quantidade);
            return 1;
        }
        for (int i = 0; i < quantidade; ++i) {
            double x, y;
            const auto ponto = amostragem::pontoDigital(caso.metodo, i, m);
            if (!(entrada >> x >> y) || x != ponto.x / escala || y != ponto.y / escala) {
                std::fprintf(stderr, "%s: divergencia no ponto de indice %d\n", caso.arquivo, i);
                return 1;
            }
        }
        entrada >> std::ws;
        if (!entrada.eof()) {
            std::fprintf(stderr, "%s: dados extras apos os pontos\n", caso.arquivo);
            return 1;
        }
        std::printf("%s: %d pontos identicos, na mesma ordem\n", caso.arquivo, quantidade);
    }
}
