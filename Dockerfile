# Site público (openchord.grooveops.dev, issue #46): a mesma página do artefato, com apresentação,
# simulador e 3D, gerada aqui dentro por make artefato e servida pelo nginx. O Dokploy constrói esta
# imagem a cada merge no main. A versão do emsdk é a de tools/toolchains.sh.
FROM emscripten/emsdk:7.0.5 AS build
WORKDIR /src
COPY . .
# TC=/ aponta o Makefile para o emsdk da imagem (/emsdk), no lugar de build/toolchains. O PATH da
# imagem começa por /emsdk, que tem uma pasta node, e o make tenta executá-la: o diretório do node de
# verdade vai na frente.
RUN PATH="$(dirname "$(command -v node)"):$PATH" make artefato TC=/

FROM nginx:1.29-alpine
COPY site/deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/build/artefato /usr/share/nginx/html
