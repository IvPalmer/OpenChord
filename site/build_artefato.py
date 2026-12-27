#!/usr/bin/env python3
"""Empacota as três vistas sem alterar suas fontes nem o protocolo do áudio."""
import pathlib
import shutil
import subprocess
import sys

if len(sys.argv) != 5:
    sys.exit('uso: build_artefato.py <build/site> <build/sim> <site> <saída>')
apresentacao, sim, site, saida = map(pathlib.Path, sys.argv[1:])
try:
    saida.mkdir(parents=True, exist_ok=True)
    for origem, nome, tema in [(apresentacao/'index.html', 'presentation.html', False),
                               (sim/'index.html', 'simulator.html', True),
                               (sim/'visualizador.html', 'visualizador.html', True)]:
        pagina = origem.read_text(encoding='utf-8')
        if nome == 'visualizador.html':
            # O exportador antigo omite tipo ao salvar; só o pacote recebe a compatibilidade.
            antigo = 'localStorage.setItem(CORES_CHAVE, JSON.stringify(cores))'
            if pagina.count(antigo) != 1:
                sys.exit('visualizador: gravação de cores ausente ou repetida')
            pagina = pagina.replace(antigo, 'localStorage.setItem(CORES_CHAVE, JSON.stringify({ tipo: "openchord.cores", ...cores }))')
        ponte = '<script src="artefato_ponte.js"></script>'
        if pagina.count('<head>') != 1:
            sys.exit(f'{origem}: head ausente ou repetido')
        pagina = pagina.replace('<head>', '<head>\n'+ponte, 1)
        if tema:
            pagina = pagina.replace('<html ', '<html class="tema-artefato" ', 1)
            pagina = pagina.replace('</head>', '<link rel="stylesheet" href="artefato.css">\n</head>', 1)
        (saida/nome).write_text(pagina, encoding='utf-8')
    for origem, nome in [(site/'artefato.html', 'index.html'), (sim/'worklet.js', 'worklet.js'),
                          (site.parent/'firmware/web/cores.js', 'cores.js')]:
        shutil.copyfile(origem, saida/nome)
    for nome in ['artefato.css', 'artefato.js', 'artefato_ponte.js']:
        shutil.copyfile(site/nome, saida/nome)
    (saida/'previa').mkdir(exist_ok=True)
    for imagem in (site/'previa').glob('*.png'):
        shutil.copyfile(imagem, saida/'previa'/imagem.name)
    (saida/'fontes').mkdir(exist_ok=True)
    for fonte in (site/'fontes').iterdir():
        if fonte.suffix == '.woff2' or fonte.name.endswith('-OFL.txt'):
            shutil.copyfile(fonte, saida/'fontes'/fonte.name)
    subprocess.run([sys.executable, str(site/'manual/build_manual.py'), str(saida)], check=True)
    manual = (saida/'manual.html').read_text(encoding='utf-8')
    (saida/'manual.html').write_text(manual.replace('<head>', '<head>\n<script src="artefato_ponte.js"></script>', 1), encoding='utf-8')
    subprocess.run([sys.executable, str(site/'manual/passo/build_passo.py'), str(saida)], check=True)
    animado = (saida/'passo-a-passo.html').read_text(encoding='utf-8')
    (saida/'passo-a-passo.html').write_text(animado.replace('<head>', '<head>\n<script src="artefato_ponte.js"></script>', 1), encoding='utf-8')
except subprocess.CalledProcessError:
    sys.exit('o manual de montagem não foi gerado')
except OSError as erro:
    sys.exit(f'não foi possível montar o artefato: {erro}')
print(f'artefato: {saida}/index.html')
