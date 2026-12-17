#!/usr/bin/env python3
"""Após make site artefato, rode python3 site/verificar_rolagem.py --channel chrome.

Requer Playwright para Python. Sem --channel, usa o Chromium do Playwright.
"""
import argparse
import asyncio
import math
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from threading import Thread

from playwright.async_api import async_playwright


# Roda dentro da janela que contém o canvas. A sonda do render lê o DOM
# depois das escritas, inclusive se o rAF de controle vier antes do site.
SONDA = r"""() => {
  const rel = window.rel = {quadros:0, raf:0, erros:[], cenas:[], leituras:[], etiquetas:0, movimentos:0};
  const secoes=[...document.querySelectorAll('main section')];
  const anotacoes=[...document.querySelectorAll('#etiquetas .anotacao')];
  const reduzir=matchMedia('(prefers-reduced-motion: reduce)').matches;
  let anterior, ultimaVelocidade, ultimoY, atraso=0;
  const gesto=()=>{rel.ultimoGesto=performance.now();};
  gesto();
  addEventListener('wheel',gesto,{passive:true});
  addEventListener('scroll',gesto);
  rel.encerrar=()=>{
    removeEventListener('wheel',gesto);
    removeEventListener('scroll',gesto);
    cancelAnimationFrame(rel.id);
    delete window.__verificarQuadro;
    delete rel.encerrar;
  };
  function falha(m) {
    if (rel.erros.length<6) rel.erros.push([scrollY, m]);
  }
  const colide=(a,b,m=0)=>a.x<b.x+b.w+m && a.x+a.w>b.x-m && a.y<b.y+b.h+m && a.y+a.h>b.y-m;
  function fios(r) {
    const l=r.linha, caixas=[];
    for(let i=0;i<l.length;i+=4){
      const [x,y,u,v]=l.slice(i,i+4);
      if (![x,y,u,v].every(Number.isFinite)) falha('fio inválido');
      caixas.push({x:Math.min(x,u),y:Math.min(y,v),w:Math.abs(x-u),h:Math.abs(y-v)});
    }
    return caixas;
  }
  function conferir(q) {
    const {aparelho:b,etiquetas,textos,largura:w,altura:h}=q;
    if(!(b.w>0 && b.h>0 && b.x>=0 && b.y>=0 && b.x+b.w<=w && b.y+b.h<=h)) falha('projeção fora do canvas');
    // __layout omite nós ocultos. A opacidade de uma anotação antiga
    // deve estar zerada até quando visibility já a tirou do diagnóstico.
    const ativas=secoes.filter(s=>Number(getComputedStyle(s.firstElementChild).opacity)>0);
    for(const el of anotacoes){
      if(Number(getComputedStyle(el).opacity)===0) continue;
      const cena=el.dataset.cena;
      if(ativas.length!==1 || ativas[0].id!==cena ||
         (el.querySelector('[class^="callout-"]') && !['inicio','tocar'].includes(cena))){
        falha('etiqueta fora de cena: '+el.textContent+' / '+ativas.map(s=>s.id).join());
      }
    }
    const a=q.area;
    const mx=a?(a.right-a.left)*.065:0,my=a?(a.bottom-a.top)*.065:0;
    if(!a || b.x<a.left+mx-1 || b.y<a.top+my-1 || b.x+b.w>a.right-mx+1 || b.y+b.h>a.bottom-my+1) falha('modelo sem margem em areaQuadro');
    for(const t of textos) if(colide(b,t,1)) falha('aparelho / '+t.texto);
    for(const [i,r] of etiquetas.entries()){
      if(colide(b,r,1)) falha('aparelho / '+r.texto);
      const linhas=fios(r);
      for(const t of [...textos,...etiquetas.slice(0,i)]){
        if(colide(t,r,1)||linhas.some(f=>colide(f,t,1))) falha(r.texto+' / '+t.texto);
        if(t.linha && fios(t).some(f=>colide(f,r,1)||linhas.some(g=>colide(f,g,1)))) falha('fios / '+t.texto);
      }
    }
  }
  window.__verificarQuadro=()=>{
    const q=__layout();
    rel.quadros++;
    conferir(q);
    if(Math.abs(q.y-scrollY)>1) falha('scroll atrasado');
    const topos=secoes.map(s=>s.getBoundingClientRect().top/q.altura);
    const indice=topos.filter(t=>t<=.5).length-1;
    const proxima=topos.findIndex((t,i)=>i>0 && t>.2);
    const esperado=proxima<0?secoes.length-1:proxima-1+Math.max(0,(.8-topos[proxima])/.6);
    if(reduzir ? q.posicao!==indice && !topos.some(t=>Math.abs(t-.5)<.002)
               : Math.abs(q.posicao-esperado)>.005) falha('pose atrasada');
    const atual=secoes[indice];
    const titulo=atual?.querySelector('h1,h2,.comandos-tocar');
    if(titulo && q.textos.some(t=>t.texto===titulo.textContent.trim()) &&
       !rel.leituras.includes(atual.id)) rel.leituras.push(atual.id);
    if(!rel.cenas.includes(q.cena)) rel.cenas.push(q.cena);
    rel.etiquetas+=q.etiquetas.length;
    if(anterior && anterior.y!==q.y){
      rel.movimentos++;
      const passo=Math.abs(q.y-anterior.y)/q.altura;
      if(!reduzir && passo>0 && passo<.05){
        const caixa=q.aparelho,velha=anterior.aparelho,dy=q.y-anterior.y;
        const velocidade=[(caixa.x-velha.x)/dy,(caixa.y-velha.y)/dy];
        if(Math.abs(velocidade[0])+Math.abs(velocidade[1])>6) falha('salto de câmera');
        if(ultimaVelocidade && Math.abs(velocidade[0]-ultimaVelocidade[0])+Math.abs(velocidade[1]-ultimaVelocidade[1])>2) falha('pico de velocidade da câmera');
        ultimaVelocidade=velocidade;
      }else ultimaVelocidade=null;
    }
    anterior=q;
  };
  function observar(){
    rel.raf++;
    const q=__layout();
    conferir(q);
    // O rAF da sonda pode preceder o desenho deste ciclo. O quadro
    // anterior já deve ter acompanhado o valor lido no ciclo anterior.
    if(Math.abs(q.y-scrollY)>1 && Math.abs(q.y-ultimoY)>1){
      if(++atraso>1) falha('rolagem sem render');
    }else atraso=0;
    ultimoY=scrollY;
    rel.id=requestAnimationFrame(observar);
  }
  window.__verificarQuadro();
  observar();
}"""


# A amostra inicial pertence à mesma tarefa JS que move a página. Além da
# posição final, registra qualquer desvio intermediário e o contexto da falha.
ESTABILIDADE = r"""async acao => {
  const rodas=[], focos=[];
  const roda=e=>rodas.push(e.deltaY);
  const foco=e=>focos.push(e.target.id || e.target.tagName);
  addEventListener('wheel',roda,{passive:true});
  addEventListener('focusin',foco);
  if(acao==='meio'){
    history.replaceState(null,'',location.pathname+location.search);
    scrollBy(0,innerHeight*.12);
  }else if(acao==='topo'){
    scrollTo(0,0);
  }
  const medir=()=>({y:scrollY, altura:document.documentElement.scrollHeight,
    secoes:[...document.querySelectorAll('main section')].map(s=>s.getBoundingClientRect().height)});
  const inicial=medir();
  let desvio=null, id;
  function conferir(){
    if(!desvio && scrollY!==inicial.y) desvio=medir();
  }
  function observar(){conferir(); id=requestAnimationFrame(observar);}
  addEventListener('scroll',conferir);
  observar();
  await new Promise(r=>setTimeout(r,1000));
  conferir();
  cancelAnimationFrame(id);
  removeEventListener('scroll',conferir);
  removeEventListener('wheel',roda);
  removeEventListener('focusin',foco);
  return {inicial,desvio,final:medir(),rodas,focos,cena:__layout().cena};
}"""


async def verificar_estabilidade(frame, acao):
    dados = await frame.evaluate(ESTABILIDADE, acao)
    y = dados['inicial']['y']
    if dados['desvio'] or dados['final']['y'] != y or (acao == 'topo' and y != 0):
        raise RuntimeError(f'Scroll instável após {acao}: {dados}')
    return y


class Servidor(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


async def varrer(page, frame, sentido, passo):
    caixa = await frame.locator('#cena').bounding_box()
    await page.mouse.move(caixa['x'] + caixa['width'] * .48, caixa['y'] + caixa['height'] * .46)
    distancia = await frame.evaluate('''sentido => sentido>0 ?
        document.documentElement.scrollHeight-innerHeight-scrollY : scrollY''', sentido)
    if distancia < 100:
        raise RuntimeError('Percurso insuficiente')
    await frame.evaluate(SONDA)
    # Prazo absoluto de 16 ms. Uma resposta lenta do protocolo não serializa
    # os eventos seguintes. Só esperamos a drenagem no fim da sequência.
    loop = asyncio.get_running_loop()
    inicio = loop.time()
    envios = []
    for i in range(math.ceil(distancia / passo)):
        await asyncio.sleep(max(0, inicio + i * .016 - loop.time()))
        envios.append(asyncio.create_task(page.mouse.wheel(0, sentido * passo)))
    await asyncio.gather(*envios)
    # Chegar ao extremo não significa que o último wheel foi processado.
    # Separa gestos sem interromper a amostragem ou pausar entre os pulsos.
    await frame.wait_for_function('''s => performance.now()-rel.ultimoGesto>=150 &&
        (s>0 ? scrollY>=document.scrollingElement.scrollHeight-document.scrollingElement.clientHeight-4 : scrollY<=1)''',
                                  arg=sentido, timeout=5000)
    rel = await frame.evaluate('''async () => {
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      rel.encerrar();
      return {...rel, dpr:devicePixelRatio, p95:__perf.p95Ms};
    }''')
    print('↓' if sentido > 0 else '↑', len(envios), 'eventos', rel, flush=True)
    if (rel['erros'] or len(rel['cenas']) != 7 or len(rel['leituras']) != 7
            or rel['movimentos'] < 15 or rel['raf'] < 15):
        raise RuntimeError('Colisão, atraso ou cobertura insuficiente')
    if caixa['width'] >= 1000 and not rel['etiquetas']:
        raise RuntimeError('Nenhuma etiqueta observada')


async def pronto(frame):
    await frame.wait_for_function('''() => window.__perf?.frames>0 &&
        document.fonts.status==="loaded" && Math.abs(__layout().y-scrollY)<1.1''')


async def testar(browser, base, artefato, dpr, reduzir):
    erros = []
    page = await browser.new_page(viewport={'width': 1440, 'height': 900},
                                  device_scale_factor=dpr, reduced_motion=reduzir)
    page.on('pageerror', lambda e: erros.append(str(e)))
    pasta = 'artefato' if artefato else 'site'
    print(pasta, dpr, reduzir, flush=True)
    try:
        await page.goto(f'{base}/{pasta}/index.html?perf=1')
        frame = page.frame(url=re.compile(r'/presentation\.html\?perf=1')) if artefato else page.main_frame
        if not frame:
            raise RuntimeError('Iframe de apresentação ausente')
        await pronto(frame)
        await varrer(page, frame, 1, 44)
        await varrer(page, frame, -1, 93)
        # Confere a âncora, recarrega fora dela e cruza o breakpoint.
        await frame.evaluate("location.hash='som'")
        await frame.wait_for_function("() => __layout().cena==='som'")
        meio = await verificar_estabilidade(frame, 'meio')
        await pronto(frame)
        async with page.expect_event('framenavigated', predicate=lambda f: f == frame):
            await frame.evaluate('() => setTimeout(()=>location.reload(), 0)')
        await pronto(frame)
        primeiro = await frame.evaluate('__perf.primeiroY')
        if abs(primeiro - meio) >= 2:
            raise RuntimeError(f'Primeiro quadro em {pasta}: esperado {meio}, obtido {primeiro}')
        await frame.wait_for_function("y => Math.abs(__layout().y-y)<2 && __layout().cena==='som'", arg=meio)
        # Confere também depois da pintura, caso uma segunda restauração
        # nativa desfaça a primeira. Não reposicionar antes desta asserção.
        await frame.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        atual = await frame.evaluate('() => ({y:scrollY, cena:__layout().cena})')
        if abs(atual['y'] - meio) >= 2 or atual['cena'] != 'som':
            raise RuntimeError(f'Reload instável em {pasta}: esperado {meio}, obtido {atual}')
        # Desconta a barra de abas para testar a área útil de 1024 × 640.
        barra = page.viewport_size['height'] - await frame.evaluate('innerHeight')
        await page.set_viewport_size({'width': 1024, 'height': 640 + barra})
        await frame.wait_for_function('() => innerWidth===1024 && Math.abs(__layout().altura-640)<=1')
        await verificar_estabilidade(frame, 'resize')
        if await frame.evaluate('__layout().cena') != 'som':
            raise RuntimeError('Resize perdeu a cena som')
        await verificar_estabilidade(frame, 'topo')
        await frame.wait_for_function("() => __layout().y===0")
        await varrer(page, frame, 1, 32)
        await varrer(page, frame, -1, 64)
        await page.set_viewport_size({'width': 473, 'height': 520})
        await frame.wait_for_function("() => __layout().largura<=473 && __layout().altura<=520")
        await verificar_estabilidade(frame, 'resize')
        await verificar_estabilidade(frame, 'topo')
        await frame.wait_for_function("() => __layout().y===0")
        await varrer(page, frame, 1, 32)
        await varrer(page, frame, -1, 66)
        if erros:
            raise RuntimeError(erros)
    finally:
        await page.close()


async def testar_palco(browser, base, artefato, largura, altura):
    # Etapa de toque real, separada da varredura de rolagem do desktop.
    contexto = await browser.new_context(viewport={'width': largura, 'height': altura},
                                        device_scale_factor=2, is_mobile=True, has_touch=True)
    # Exercita o fallback usado no app, onde fullscreen nativo é recusado.
    await contexto.add_init_script("Element.prototype.requestFullscreen=()=>Promise.reject(new DOMException('Fullscreen blocked','NotAllowedError'))")
    page = await contexto.new_page()
    erros = []
    page.on('pageerror', lambda e: erros.append(str(e)))
    try:
        pasta = 'artefato' if artefato else 'site'
        await page.goto(f'{base}/{pasta}/index.html?perf=1')
        frame = page.frame(url=re.compile(r'/presentation\.html\?perf=1')) if artefato else page.main_frame
        assert frame, 'Iframe de apresentação ausente'
        await pronto(frame)
        if largura > altura:
            await frame.evaluate("document.getElementById('tocar').scrollIntoView({behavior:'instant'})")
            await frame.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        salvo = await frame.evaluate('scrollY')
        await frame.locator('.comandos-tocar [data-palco]' if largura > altura else '.palco-entrar').click()
        await frame.wait_for_function('window.__palco?.().ativo && document.getElementById("cena").getAttribute("aria-busy")===null')
        await frame.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        await page.mouse.wheel(0, 240)
        await frame.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        assert await frame.evaluate('scrollY') == salvo, 'Palco alterou scrollY'
        for seletor in ['main', 'nav', 'footer', '#etiquetas']:
            assert not await frame.locator(seletor).first.is_visible(), f'{seletor} visível no palco'
        q = await frame.evaluate('__palco()')
        b, a = q['aparelho'], q['area']
        assert b['x'] >= a['left'] and b['y'] >= a['top'], 'Aparelho fora da área livre'
        assert b['x']+b['w'] <= a['right'] and b['y']+b['h'] <= a['bottom'], 'Aparelho cortado'
        assert max(b['w']/q['largura'], b['h']/q['altura']) >= .92, 'Palco pequeno na viewport'
        if artefato:
            await page.wait_for_function("document.documentElement.classList.contains('palco-moldura')")
            assert not await page.locator('nav').is_visible(), 'Abas da moldura visíveis'
            caixa = await page.locator('iframe').bounding_box()
            vw, vh = await page.evaluate('[innerWidth,innerHeight]')
            assert abs(caixa['x']) <= 1 and abs(caixa['y']) <= 1, 'Iframe deslocado'
            assert abs(caixa['width']-vw) <= 1 and abs(caixa['height']-vh) <= 1, 'Iframe não ocupa viewport'
        tecla = q['teclas'][3]
        canvas = await frame.locator('#cena').bounding_box()
        await page.touchscreen.tap(canvas['x']+tecla['x'], canvas['y']+tecla['y'])
        assert await frame.evaluate('__palco().ultimaTecla') == 3, 'Raycast acionou tecla errada'
        await frame.locator('#palco-sair').click()
        await frame.wait_for_function('!__palco().ativo')
        await frame.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        assert abs(await frame.evaluate('scrollY')-salvo) <= 1, 'Saída não restaurou scrollY'
        assert not erros, erros
        print('palco', pasta, largura, altura, 'passou', flush=True)
    finally:
        await contexto.close()


async def testar_sim_palco(browser, base, artefato, largura, altura):
    contexto = await browser.new_context(viewport={'width':largura,'height':altura}, device_scale_factor=2, is_mobile=True, has_touch=True)
    # Exercita o fallback usado no app, onde fullscreen nativo é recusado.
    await contexto.add_init_script("Element.prototype.requestFullscreen=()=>Promise.reject(new DOMException('Fullscreen blocked','NotAllowedError'))")
    page = await contexto.new_page()
    try:
        url = f'{base}/artefato/index.html?perf=1#simulator' if artefato else f'{base}/artefato/simulator.html?perf=1'
        await page.goto(url)
        if artefato:
            await page.wait_for_selector('iframe')
            frame = page.frame(url=re.compile(r'/simulator\.html\?perf=1'))
        else:
            frame = page.main_frame
        assert frame, 'Iframe de simulador ausente'
        await frame.wait_for_selector('#tela-cheia')
        await frame.wait_for_function('window.__simPalco')
        assert await frame.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'Estouro horizontal'
        assert await frame.locator('.top').count() == 0 or not await frame.locator('.top').is_visible(), 'Menu superior visível'
        normal = await frame.locator('#device').bounding_box()
        vw0,vh0 = await frame.evaluate('[innerWidth,innerHeight]')
        if altura>largura:
            assert normal['width']/vw0>=.94 and normal['height']/vh0>=.85, 'Vertical não preenche tela'
            claras=await frame.locator('#keys .key.branca').all()
            for tecla_clara in claras:
                assert (await tecla_clara.bounding_box())['height']/vh0>=.30, 'Tecla clara pequena'
        else:
            assert normal['height']/vh0>=.90, 'Largo não preenche altura'
        await frame.locator('#tela-cheia').click()
        await frame.wait_for_function('window.__simPalco?.().ativo')
        await frame.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        for seletor in ['#debug','.abas']:
            assert not await frame.locator(seletor).first.is_visible(), seletor+' visível'
        b = await frame.locator('#device').bounding_box()
        vw,vh = await frame.evaluate('[innerWidth,innerHeight]')
        offset = await page.locator('iframe').bounding_box() if artefato else {'x':0,'y':0}
        assert b['x'] >= offset['x']-1 and b['y'] >= offset['y']-1, 'Aparelho fora da tela'
        assert b['x']+b['width'] <= offset['x']+vw+1 and b['y']+b['height'] <= offset['y']+vh+1, 'Aparelho cortado'
        assert max(b['width']/vw,b['height']/vh)>=.90, 'Simulador pequeno'
        await frame.wait_for_function("document.querySelector('#st b') && document.querySelector('#power').classList.contains('on')")
        tecla = frame.locator('#keys .key').first
        r = await tecla.bounding_box()
        toque = await contexto.new_cdp_session(page)
        await toque.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':r['x']+r['width']/2,'y':r['y']+r['height']/2}]})
        try:
            await frame.wait_for_function("[...document.querySelectorAll('#st b')].some(k=>k.textContent==='acorde' && k.nextElementSibling?.textContent.trim()!=='–')")
            assert await frame.evaluate('__simPalco().ultimaTecla') == 0, 'Toque não alcançou a tecla'
        finally:
            await toque.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
        await frame.locator('#tela-cheia').click()
        await frame.wait_for_function('!__simPalco().ativo')
        assert await frame.locator('#tela-cheia').get_attribute('aria-label') == 'Tela cheia', 'Ícone não restaurado'
        assert await frame.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'Estouro após saída'
        assert await frame.locator('#debug').is_visible(), 'Saída não restaurou debug'
        if artefato:
            await page.wait_for_function("!document.documentElement.classList.contains('palco-moldura')")
            assert await page.locator('nav').is_visible(), 'Abas não restauradas'
        print('simulador palco', artefato, largura, altura, 'passou', flush=True)
    finally:
        await contexto.close()


async def executar(base, args):
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel=args.channel, headless=not args.visivel)
        try:
            for dpr, reduzir in [(2, 'no-preference'), (1.25, 'reduce')]:
                for artefato in (False, True):
                    await testar(browser, base, artefato, dpr, reduzir)
            for artefato in (False, True):
                for largura, altura in [(390, 844), (844, 390)]:
                    await testar_palco(browser, base, artefato, largura, altura)
                for largura, altura in [(390,844),(360,640),(844,390),(1440,900)]:
                    await testar_sim_palco(browser, base, artefato, largura, altura)
        finally:
            await browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--channel', help='Por exemplo, chrome')
    parser.add_argument('--visivel', action='store_true')
    parser.add_argument('--repeticoes', type=int, default=1, help='Rodadas completas em navegadores novos')
    args = parser.parse_args()
    if args.repeticoes < 1:
        parser.error('Informe pelo menos uma repetição')
    build = Path(__file__).resolve().parents[1] / 'build'
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Servidor, directory=str(build))) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        try:
            for rodada in range(1, args.repeticoes + 1):
                print(f'Rodada {rodada}/{args.repeticoes}', flush=True)
                asyncio.run(executar(f'http://127.0.0.1:{http.server_port}', args))
        finally:
            http.shutdown()
