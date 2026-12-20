"""VZYN Eclipse • python eclipse.py • http://127.0.0.1:8765"""
import re, json, time, unicodedata, math, webbrowser, sys
from html import escape as E
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collections import Counter
from urllib.parse import quote

DATA="""cafeteria cafe espresso padaria|Grão|Uma pausa bem passada.|Cardápio|Espresso duplo,Latte de aveia,Bolo de limão
restaurante pizzaria hamburgueria delivery comida lanchonete sushi|Forno|Da cozinha para a sua mesa.|Menu|Entrada da casa,Prato do dia,Sobremesa
portfolio fotografo fotografia designer artista ilustracao|Traço|Uma seleção de trabalhos.|Projetos|Forma e matéria,Luz natural,Série urbana
loja ecommerce roupas tenis moda produtos boutique catalogo vendas|Orla|Peças para todos os dias.|Coleção|Camiseta essencial,Calça reta,Bolsa de lona
barbearia barbeiro corte cabelo barba|Navalha|Corte preciso. Estilo próprio.|Serviços|Corte clássico,Barba com toalha quente,Corte e barba
salao beleza manicure estetica spa|Lume|Um tempo só seu.|Cuidados|Cabelo,Unhas,Tratamentos
software aplicativo saas tecnologia startup app plataforma ia|Fluxo|Do primeiro rascunho à entrega.|Recursos|Organização,Colaboração,Relatórios
curso escola aulas ensino ingles estudos educacao|Atlas|Aprenda no seu ritmo.|Programa|Fundamentos,Prática guiada,Projeto final
evento casamento festa festival conferencia show|Encontro|Uma data para lembrar.|Programação|Recepção,Encontro principal,Encerramento
jogo games gamer rpg servidor jogos esports|Orbit|Explore além do horizonte.|Universo|Mundos,Personagens,Desafios
academia fitness treino personal esporte|Pulso|Encontre seu ritmo.|Modalidades|Força,Mobilidade,Resistência
blog jornal revista noticias artigos|Margem|Histórias para ler com calma.|Editorias|Cultura,Cidades,Ideias
imobiliaria casas apartamentos imoveis|Morada|Seu próximo endereço.|Imóveis|Apartamento,Casa,Estúdio
hotel pousada viagem turismo hospedagem|Refúgio|Dias para desacelerar.|Experiências|Acomodações,Passeios,Gastronomia
petshop veterinaria cachorro gatos banho tosa|Patas|Cuidado para seu melhor amigo.|Serviços|Banho,Tosa,Higiene
oficina carros mecanica automotiva pneus|Garagem|Seu carro pronto para a estrada.|Serviços|Revisão,Freios,Alinhamento
musica banda cantor artista dj album|Frequência|Ouça o próximo capítulo.|Discografia|Singles,Álbuns,Sessões ao vivo
advocacia advogado juridico escritorio|Almeida|Atendimento jurídico.|Áreas|Família,Contratos,Cível
clinica dentista odontologia consultorio|Sorriso|Cuide do seu sorriso.|Atendimento|Avaliação,Prevenção,Ortodontia
link bio links instagram influenciador criador|Perfil|Meus canais.|Conteúdo|Vídeos,Projetos,Contato
ong doacoes voluntariado social|Rede|Juntos pela comunidade.|Iniciativas|Educação,Cultura,Voluntariado
tecnico conserto celular reparo assistencia celulares|Repara|Seu aparelho em boas mãos.|Serviços|Diagnóstico,Troca de tela,Bateria
arquitetura interiores arquiteto decoracao|Planta|Espaços para viver.|Projetos|Residências,Interiores,Comércio
doceria confeitaria bolos brigadeiro doces|Doçura|Feito para celebrar.|Cardápio|Bolos,Brigadeiros,Tortas
agencia empresa servicos negocios consultoria marketing|Norte|Vamos tirar seu projeto do papel.|Soluções|Estratégia,Criação,Acompanhamento"""
rows=[s.split('|') for s in DATA.splitlines()]
def norm(s):
    return unicodedata.normalize('NFKD',s.lower().replace('“','"').replace('”','"')).encode('ascii','ignore').decode()
def features(s):
    c=Counter()
    for w in re.findall('[a-z0-9]+',norm(s)):
        c[w]+=4
        for i in range(len(w)-2): c['~'+w[i:i+3]]+=1
    return c
docs=[features(r[0]) for r in rows]
idf={k:1+math.log((len(docs)+1)/(1+sum(k in d for d in docs))) for k in set().union(*docs)}
def classify(s):
    q=features(s)
    def score(d):
        return sum(q[k]*v*idf[k]**2 for k,v in d.items())/math.sqrt(sum((v*idf[k])**2 for k,v in d.items()))
    best=max(range(len(rows)),key=lambda i:score(docs[i]))
    return best if score(docs[best])>4 else -1
def parse(prompts):
    p={'dark':False,'faq':False,'center':False,'art':True,'email':'','phone':'','desc':'','accent':'#c56643'}
    for i,s in enumerate(prompts):
        n=norm(s)
        if not i:
            m=re.search(r'\b(?:chamad[oa]|com o nome|de nome)\s+(.+?)(?=,|;|\s+(?:com|em|no estilo|na cor|para)\b|$)',n)
            natural=s[m.start(1):m.end(1)].strip(' "“”') if m else ''
        if not i or 'mude o tipo' in n:
            keys,name,title,label,items=rows[classify(re.split(r'[;"“]',s)[0] or s)]
            p.update(name=name,title=title,label=label,items=items.split(','),kind=keys.split()[0])
            if not i and natural:p['name']=natural
        for key,pattern in [('name','nome|chamad[oa]|marca|renomeie para'),('title','titulo|chamada'),('desc','descricao|subtitulo|texto'),('label','secao'),('items','itens|produtos|servicos|pratos')]:
            m=re.search(r'\b(?:'+pattern+r')\s*(?:[:=]\s*|["“])([^";”\n]+)',n)
            if m:
                v=s[m.start(1):m.end(1)].strip()
                if v:p[key]=[a.strip() for a in v.split(',') if a.strip()][:24] or p[key] if key=='items' else v
        if not i and not re.search(r'\b(nome|marca|chamad[oa])\s*[:="]',n):
            m=re.search('[“"]([^”"]+)[”"]',s)
            if m:p['name']=m[1]
        for key,yes,no in [('dark','preto|escuro|dark|amoled','claro|branco'),('faq','faq|perguntas','sem faq|remova.*faq|sem perguntas'),('center','centraliz','esquerda'),('art','com arte|com ilustr','sem arte|sem ilustr')]:
            if re.search(no,n):p[key]=False
            elif re.search(yes,n):p[key]=True
        for color,value in zip('verde azul roxo rosa dourado vermelho laranja cinza prata amarelo'.split(),'478267 577fe5 9365bc dd8499 c29649 c0473c e57336 888888 a6a6ab e3c048'.split()):
            if re.search(r'\b'+color+r'\b',n):p['accent']='#'+value
        for key,pattern in [('accent',r'#[a-f0-9]{6}\b'),('email',r'[\w.+-]+@[\w.-]+\.\w+'),('phone',r'\+?\d[\d ()-]{8,19}\d')]:
            m=re.search(pattern,n)
            if m:p[key]=m[0]
        if 'sem contato' in n:p.update(email='',phone='')
        if 'sem whatsapp' in n:p['phone']=''
        if 'sem email' in n:p['email']=''
        m=re.search(r'(?:adicione|inclua) (?:o )?item\s*:?\s*(.+)',n)
        if m and len(p['items'])<24:p['items'].append(s[m.start(1):].strip())
        m=re.search(r'(?:remova|exclua) (?:o )?item (\d{1,2})\b',n)
        if m and 0<int(m[1])<=len(p['items']) and len(p['items'])>1:p['items'].pop(int(m[1])-1)
    return p
def build(prompts):
    p=parse(prompts)
    name,title,label=map(E,[p['name'],p['title'],p['label']])
    bg,fg=('#101010','#faf9f4') if p['dark'] else ('#faf7ef','#201f1e')
    a=p['accent']
    align='center' if p['center'] else 'left'
    code=f"""<!doctype html><html lang="pt-BR"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{name}</title>
<style>*{{box-sizing:border-box}}body{{margin:auto;max-width:1300px;padding:0 6%;background:{bg};color:{fg};font:17px/1.55 system-ui;overflow-wrap:anywhere}}nav,footer{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border-bottom:1px solid {fg}44;padding:22px 0}}nav b{{font-size:22px}}a{{color:inherit;text-underline-offset:5px}}header{{text-align:{align};padding:8% 0}}h1,h2{{font:normal clamp(42px,7vw,98px)/1.02 Georgia;letter-spacing:-.045em;margin:25px 0}}h2{{font-size:38px}}.btn{{display:inline-block;padding:13px 23px;background:{fg};color:{bg};border-radius:50px;text-decoration:none}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:16px}}article,details{{border-top:2px solid {a};padding:20px 0}}summary{{cursor:pointer}}footer{{margin:50px 0;border-top:1px solid;font-size:16px}}svg{{width:100%;display:block;border-radius:18px}}small{{text-transform:uppercase;letter-spacing:.16em}}</style>
<nav><b>{name}</b><a href="#lista">{label}</a></nav>"""
    yield 'Identidade · '+p['kind'],code
    code+=f'<header><small>{name}</small><h1>{title}</h1><p>{E(p["desc"])}</p><a class=btn href="#lista">Ver {label.lower()}</a></header>'
    yield 'Capa',code
    if p['art']:
        code+=f'<svg viewBox="0 0 900 245" aria-hidden="true"><rect width="900" height="245" fill="{a}"/><circle cx="650" cy="122" r="96" fill="{bg}"/>'+''.join(f'<path d="M-10 {i*12} Q300 {350-i*16} 510 {126+i*6} T940 {i*12}" fill="none" stroke="{fg}" opacity=".7"/>' for i in range(23))+'</svg>'
        yield 'Ilustração vetorial',code
    code+=f'<h2 id="lista">{label}</h2><section>'
    for i,x in enumerate(p['items']):
        code+=f'<article><small>{i+1:02}</small><h3>{E(x)}</h3></article>'
        yield 'Conteúdo '+str(i+1),code+'</section>'
    code+='</section>'
    if p['faq']:
        code+=f'<h2>Perguntas frequentes</h2><details><summary>O que encontro aqui?</summary>{E(", ".join(p["items"]))}.</details><details><summary>Como consultar as opções?</summary><a href="#lista">Veja {label.lower()}</a></details>'
        yield 'Perguntas',code
    phone=re.sub(r'\D','',p['phone'])
    code+='<footer><b>'+name+'</b>'
    if phone:code+=f'<a href="https://wa.me/{phone}">WhatsApp</a>'
    if p['email']:code+='<a href="mailto:'+E(p['email'])+'">'+E(p['email'])+'</a>'
    yield 'Pronto',code+'<a href="#">Voltar ao topo</a></footer></html>'
UI=r'''<!doctype html><html lang=pt-BR><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>VZYN Eclipse</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1260px;padding:22px 5%;background:#030303;color:#fafafa;font:16px system-ui;color-scheme:dark}body:before,body:after{content:"";position:fixed;z-index:-1;pointer-events:none}body:before{inset:0;background:radial-gradient(ellipse 51% 46% at 55% 67%,#797979,#252525 35%,transparent 78%)}body:after{width:155vw;height:108vh;top:72%;left:-8vw;transform:rotate(-18deg);background:linear-gradient(178deg,#555,#101010 8%,#000 27%);border-radius:50%;box-shadow:0 -1px 2px #ccc,0 -48px 0 -1px #060606,0 -49px #383838,0 -120px 0 -1px #050505,0 -121px #303030}
nav,.row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}nav{justify-content:space-between}b{letter-spacing:-.5px}b:before{content:"";display:inline-block;width:21px;height:21px;border-radius:50%;box-shadow:inset 4px -3px white;margin-right:10px;vertical-align:middle}
main{max-width:770px;margin:14vh auto 0}h1{font-size:clamp(40px,6vw,74px);line-height:1.04;letter-spacing:-.065em;font-weight:500;text-align:center;margin:0 0 32px}i{font-family:Georgia;color:#bcbcbc;font-weight:400}button,select{border:1px solid #ffffff29;color:white;background:#101010;border-radius:30px;padding:11px 15px;cursor:pointer;font:14px system-ui;max-width:100%}button:hover,select:hover{background:#353535}button:disabled{opacity:.45}#send{background:white;color:black;font-weight:650;margin-left:auto}.box{padding:15px;background:#111111f5;border:1px solid #444;border-radius:23px;box-shadow:0 15px 70px #0006}textarea{background:none;border:0;color:white;resize:vertical;width:100%;font:16px/1.5 system-ui;min-height:105px;padding:5px}textarea:focus{outline:1px solid #777}small,summary,p{color:#c2c2c2;font-size:14px;line-height:1.6}summary{cursor:pointer}details,.row{margin-top:12px}#work{min-width:0}iframe,#source{width:100%;height:66vh;border:none;border-radius:16px;background:#151515;margin:15px auto 0;display:block}#source{font:14px/1.55 monospace;padding:14px}[hidden]{display:none!important}body.active main{display:grid;grid-template-columns:minmax(280px,32%) 1fr;gap:24px;margin:40px auto;max-width:none}.active h1{display:none}progress{width:100%;accent-color:white;height:5px}#log{white-space:pre-wrap;overflow-wrap:anywhere;max-height:118px;overflow:auto}#status{display:block;margin:14px 0}#versions{width:100%}@media(max-width:780px){body.active main{display:flex;flex-direction:column;gap:4px;margin:22px auto}.active textarea{min-height:70px}.active #examples,.active #log{display:none}iframe,#source{height:48vh}.active #versions{margin:0}button{padding:10px 12px}main{margin-top:11vh}}
</style><style>
body{background:#070708;max-width:1480px;padding:24px 4%}body:before{background:radial-gradient(ellipse 60% 52% at 50% 38%,#262629,transparent 75%)}body:after{top:80%;background:linear-gradient(178deg,#444,#0d0d0e 7%,#000 26%);opacity:.55}nav{padding-bottom:17px;border-bottom:1px solid #ffffff1a}nav b{font-weight:500;letter-spacing:.4px}nav b:before{box-shadow:inset 4px -3px #fff,0 0 15px #aaa6}main{margin-top:7vh;max-width:745px}h1{font-size:clamp(42px,6vw,78px);margin:10px auto 34px}.orbit{margin:auto;width:88px;height:88px;border-radius:50%;background:radial-gradient(circle at 61% 68%,#030303 57%,#282828 73%,#eee 79%);box-shadow:-5px -5px 19px #fff4,inset 1px 1px 2px white;position:relative}.orbit:before,.orbit:after{content:"";position:absolute;inset:34% -39%;border-radius:100%;border:1px solid #aaa8;transform:rotate(-22deg)}.orbit:after{transform:rotate(-30deg);border-color:#aaa4}.intro{text-align:center;letter-spacing:.22em;font-size:12px;margin:23px 0;color:#ccc}.box{background:linear-gradient(145deg,#1f1f22,#101011);box-shadow:0 22px 56px #0006;padding:18px;border-radius:25px}.box:focus-within{border-color:#aaa}textarea:focus{outline:none}textarea::placeholder{color:#aaa}#send,#down{background:#f7f7f5;color:black;font-weight:600;padding-inline:22px}#examples{justify-content:center;margin:20px 0}#status{font-size:14px}#versions{border-radius:12px;padding:14px}summary{padding:10px 0}#log{color:#999}.active .orbit,.active .intro,body:not(.active) #tips{display:none}#work{background:#131315;border:1px solid #333;border-radius:22px;padding:10px}#work .row{margin:0;gap:5px}#work button,#tips button{font-size:13px;padding:10px 12px}iframe,#source{height:73vh}body.focus main{display:block}body.focus main>div:first-child{display:none}body.focus iframe,body.focus #source{height:78vh}#source{font:14px/1.65 monospace;background:#09090a;color:#dadad8}button:focus-visible{outline:2px solid white}button:hover{border-color:#aaa}
@media(max-width:780px){body{padding:15px 4%}main{margin-top:5vh}.active main{margin-top:12px!important}.active nav{padding-bottom:10px}.active #work{order:-1}.active iframe,.active #source{height:43svh;margin-top:9px}.active .box{padding:10px;margin-top:8px}.active #q{min-height:46px;height:58px}.active #work button{padding:9px 8px}.orbit{width:68px;height:68px}#examples{gap:6px}#examples button{font-size:13px}#work{padding:7px}#status{margin:8px 0}.active #tips{flex-wrap:nowrap;overflow:auto}.active #tips button{flex-shrink:0}#down{margin-left:auto}}
</style><nav><b>VZYN / Eclipse</b><button onclick="fresh()">Novo projeto</button></nav>
<main><div><div class=orbit></div><div class=intro>ECLIPSE  /  02</div><h1>O que você quer<br><i>colocar no ar?</i></h1><div class=box><textarea id=q maxlength=2400 placeholder='Descreva seu site. Ex.: cafeteria "Luar" em verde escuro, com cardápio e FAQ'></textarea><div class=row><small>◌ Python local</small><button id=send onclick="run()">Gerar site</button></div></div>
<div id=examples class=row><button onclick="example(0)">Cafeteria</button><button onclick="example(1)">Portfólio</button><button onclick="example(2)">Loja</button><button onclick="example(3)">Aplicativo</button></div>
<div class=row id=tips><button onclick="quick(this.textContent)">Editorial</button><button onclick="quick(this.textContent)">Vitrine</button><button onclick="quick(this.textContent)">Compacto</button><button onclick="quick(this.textContent)">Tema claro</button><button onclick="quick(this.textContent)">Tema escuro</button><button onclick="quick(this.textContent)">Com FAQ</button><button onclick="quick(this.textContent)">Sem arte</button></div><small id=status role=status>Sem API · Seus pedidos ficam neste navegador</small><progress hidden id=prog></progress>
<select id=versions aria-label="Versões" onchange="restore(this.value)"></select><p id=log></p>
<details><summary>Como escrever o pedido</summary><p>Use aspas para a marca. Separe campos com ponto e vírgula. Exemplo: nome: Brisa; título: Uma coleção leve; descrição: Feito à mão; itens: Camisa R$ 70, Bolsa R$ 90; WhatsApp 5511999999999.</p><p>Depois, experimente “tema claro, centralizado, com FAQ”, “sem arte”, “sem contato” ou “cor #c15a40”. Para mudar de segmento use “mude o tipo para loja”. O classificador usa 25 categorias e modelos editáveis. Revise textos e preços. Use também “sobre: Nosso estúdio”, “horário: Seg a sex”, “instagram: @marca”, “botão: Ver peças”, “adicione item Livro R$ 19,90” ou “remova item 2”. Gera páginas estáticas, sem pagamentos ou login.</p><button onclick="wipe()">Apagar histórico local</button></details></div>
<div id=work hidden><div class=row><button onclick="view(false)">Prévia</button><button onclick="view(true)">HTML</button><button onclick="widthMode()">360 px</button><button id=expand onclick="flip()">Ampliar</button><button id=down onclick="downloadSite()">Baixar HTML</button></div><iframe title="Site gerado" sandbox></iframe><textarea id=source hidden readonly></textarea></div></main>
<script>
const $=id=>document.getElementById(id),frame=document.querySelector('iframe'),samples=['Cafeteria "Luar" verde escuro com FAQ; título: Café de origem; itens: Coado R$ 8, Mocha R$ 14, Bolo R$ 12','Portfólio de fotografia "Ana Prado" claro centralizado; título: Retratos do cotidiano; itens: São Paulo, Maré baixa, Interior','Loja "Forma" dourado escuro; itens: Vaso R$ 89, Jarra R$ 120, Prato R$ 45','App "Nimbo" prata escuro com FAQ; título: Sua rotina organizada; descrição: Planeje a semana em um único lugar.']

const clean=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
function interpret(s){
return s.replace(/\b(?:faq|perguntas)\s*(?:não|nao)/gi,'sem faq').replace(/[“”]/g,'"').replace(/\b(?:troque|mude|altere|coloque|defina)\s+(?:o |a )?(nome|título|titulo|descrição|descricao|itens|produtos|serviços)\s+(?:para|por|como)\s+["']?([^";\n]+)["']?/gi,'$1: $2')
.replace(/\b(?:chamada|chamado|de nome)\s+([^",;\n]+?)(?=\s+(?:com|em|tema|estilo|na cor|para|preto|verde|azul)\b|[,;.\n]|$)/gi,'nome: $1;')
.replace(/(?:retire|tire|exclua|remova)\s+(?:a |o )?(?:ilustração|imagem|arte|desenho)/gi,'sem arte')
.replace(/(?:retire|tire|exclua|remova)\s+(?:a |o )?(faq|perguntas|contato|whatsapp)/gi,'sem $1')
.replace(/(?:modo noturno|fundo escuro|fundo preto)/gi,'escuro')
.replace(/(?:fundo branco|modo diurno)/gi,'claro')
.replace(/(?:galeria de fotos|fotógrafa)/gi,'fotografia')
.replace(/(?:e-commerce|vitrine virtual)/gi,'loja')
.replace(/(?:lista de preços|cardápio|menu)\s*[:=]/gi,'itens:')
.replace(/(\d),(\d{2})(?!\d)/g,'$1.$2')}
function styleSite(html,requests){
let mode='auto',about='',hours='',cta='',font='',accent='',base='',social=''
for(let raw of requests){
let s=clean(raw)
if(/editorial|revista/.test(s))mode='editorial'
if(/vitrine|grade|cards/.test(s))mode='vitrine'
if(/compact[oa]|em lista/.test(s))mode='compacto'
if(/sem serifa|moderno|moderna/.test(s))font='system-ui'
else if(/serifa|classico|classica/.test(s))font='Georgia'
if(/monocrom|preto e branco/.test(s))accent='#909090'
if(/(?:vermelh|dourad|azul|rosa|verde|prata|amarelo|laranja|roxo|#[a-f0-9]{6})/.test(s))accent=''
if(/preto e branco|fundo preto|amoled/.test(s))base='black'
else if(/claro|escuro|branco/.test(s))base=''
for(let part of raw.split(/[;\n]/)){
let pair=part.match(/^\s*([^:=]+)[:=]\s*(.+)/)
if(!pair)continue
let key=clean(pair[1]).trim(),v=pair[2].trim()
if(key==='sobre')about=v
if(key==='horario')hours=v
if(key==='botao')cta=v
if(key==='instagram'&&/^@?[\w.]{1,30}$/.test(v))social=v.replace('@','')
}
if(s.includes('sem sobre'))about=''
if(s.includes('sem horario'))hours=''
if(s.includes('sem instagram'))social=''
}
const safe=x=>x.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
if(base)html=html.replaceAll('#faf7ef','#101010').replaceAll('#201f1e','#faf9f4')
if(accent){let old=html.match(/solid (#[\da-f]{6});padding:20px/);if(old)html=html.replaceAll(old[1],accent)}
let color=html.match(/solid (#[\da-f]{6});padding:20px/)?.[1]||'#888888'
if(mode==='auto')mode=/Cardápio|Menu|Serviços|Programa/.test(html)?'compacto':/Coleção|Produtos|Recursos|Imóveis/.test(html)?'vitrine':'editorial'
let css='body{padding-bottom:50px}nav b:before{content:"";display:inline-block;width:.7em;height:.7em;border-radius:50%;background:'+color+';margin-right:10px}h1,h2{font-family:'+(font|| (mode==='vitrine'?'system-ui':'Georgia'))+'}h3{margin:8px 0}header p{max-width:50ch;margin:20px auto 26px 0}header[style] p{margin-inline:auto}small{font-size:12px}aside{padding:32px 0;max-width:680px;white-space:pre-wrap}article{break-inside:avoid}'+
(mode==='compacto'?'section{display:block}article{display:flex;align-items:center;gap:24px;padding:14px 0}article h3{flex:1;font-weight:500}svg{max-height:130px}':
mode==='vitrine'?'article{padding:25px;border-radius:18px;background:color-mix(in srgb,'+color+' 14%,transparent);border:0}h1{font-weight:750}article small{border:1px solid;padding:5px 10px;border-radius:20px}h3{margin-top:26px}':
'@media(min-width:720px){body:has(>svg){display:grid;grid-template-columns:1fr 42%;align-items:center;column-gap:4%}body>*{grid-column:1/-1}body:has(>svg)>header{grid-column:1}body>svg{grid-column:2;height:360px;object-fit:cover}h1{font-size:clamp(45px,6vw,83px)}}article h3{font:italic 29px Georgia}')
html=html.replace('</style>',css+'</style>').replace('<svg viewBox','<svg preserveAspectRatio="xMidYMid slice" viewBox')
if(cta)html=html.replace(/(<a class=btn[^>]*>)[^<]*/,(_,a)=>a+safe(cta))
return html.replace(/(\d)\.(\d\d)(?=<\/h3>)/g,'$1,$2').replace('<footer>',()=> (about?'<aside><h2>Sobre</h2>'+safe(about)+'</aside>':'')+(hours?'<p>Horário · '+safe(hours)+'</p>':'')+'<footer>'+(social?'<a href="https://instagram.com/'+social+'">@'+social+'</a>':''))
}
function quick(s){if(!busy){if($("q").value.trim()){ $("q").value+="; "+s;return }$('q').value=s;run()}}
function flip(){if(busy)return;document.body.classList.toggle('focus');$('expand').textContent=document.body.classList.contains('focus')?'Voltar':'Ampliar'}

let prompts=[],past=[],busy=false
try{past=JSON.parse(localStorage.eclipse2||'[]')}catch{}
function example(i){$('q').value=samples[i];$('q').focus()}
function view(code){frame.hidden=code;$('source').hidden=!code}
function widthMode(){view(false);frame.style.maxWidth=frame.style.maxWidth?'':'360px'}
function menu(){$('versions').replaceChildren(new Option('Versões salvas · '+past.length,''),...past.map((x,i)=>new Option(x.prompts[0].slice(0,24)+' / v'+x.prompts.length+' · '+x.prompts.at(-1).slice(0,18),i)))}
function show(html){$('expand').textContent='Ampliar';document.body.className='active';$('work').hidden=false;frame.srcdoc=html;$('source').value=html;$('source').scrollTop=$('source').scrollHeight}
function ready(){$('send').textContent='Aplicar mudança';$('q').placeholder='Ex.: centralize, adicione FAQ, cor #b98747';$('log').textContent=prompts.join('\n')}
function restore(i){if(i===''||busy)return;let x=past[i];prompts=x.prompts;show(x.html);ready();$('status').textContent='Versão restaurada'}
function fresh(){if(busy)return;prompts=[];$('source').value='';frame.srcdoc='';view(false);document.body.className='';$('work').hidden=true;$('q').value='';$('q').placeholder='Descreva seu site';$('send').textContent='Gerar site';$('log').textContent='';$('status').textContent='Novo projeto';menu()}
function wipe(){if(!busy&&confirm('Apagar as versões salvas neste navegador?')){localStorage.removeItem('eclipse2');past=[];fresh()}}
function downloadSite(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([$('source').value],{type:'text/html'}));a.download='index.html';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}
async function run(){
let s=$('q').value.trim();if(busy)return;if(!s){$('status').textContent='Escreva um pedido ou escolha um exemplo.';return}
let next=prompts.concat(s),prepared=next.map(interpret),old=$('source').value;busy=true;$('prog').hidden=false;$('status').textContent='Interpretando pedido…'
for(let id of ['send','down','versions','q'])$(id).disabled=true
try{
let r=await fetch('/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(prepared)})
if(!r.ok)throw Error('Pedido muito longo. Inicie outro projeto ou reduza o texto.')
let done=false
for await(let line of lines(r.body)){let [label,html]=JSON.parse(line);show(styleSite(html,next));$('status').textContent=label;done=label==='Pronto';if(label.startsWith('Identidade'))window.scrollTo(0,0)}
if(!done)throw Error('Geração interrompida')
prompts=next;ready();$('q').value=''
if(prompts.length>1&&old===$('source').value){$('status').textContent='Sem mudança visual. Use os campos do guia.';prompts=next.slice(0,-1);$('q').value=s;ready();return}
past.unshift({prompts,html:$('source').value});past=past.slice(0,25);menu()
try{localStorage.eclipse2=JSON.stringify(past);$('status').textContent='Pronto · versão salva'}catch{$('status').textContent='Sem espaço. Baixe o HTML antes de sair.'}
}catch(e){if(prompts.length)show(old);else $('work').hidden=true;$('status').textContent='Falha · '+e.message}
finally{busy=false;$('prog').hidden=true;for(let id of ['send','down','versions','q'])$(id).disabled=false}}
async function* lines(stream){let reader=stream.getReader(),d=new TextDecoder(),buf='';while(true){let {value,done}=await reader.read();if(done)break;buf+=d.decode(value,{stream:true});let parts=buf.split('\n');buf=parts.pop();yield* parts}}
menu()
</script></html>'''

class Local(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/':return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(UI.encode())
    def do_POST(self):
        if self.path!='/generate' or self.headers.get('Content-Type')!='application/json':return self.send_error(400)
        try:
            size=int(self.headers.get('Content-Length','0'))
            assert 0<size<=96000
            data=json.loads(self.rfile.read(size))
            assert isinstance(data,list) and 0<len(data)<=100 and all(isinstance(x,str) and 0<len(x)<=2400 for x in data)
        except Exception:return self.send_error(400)
        self.send_response(200)
        self.send_header('Content-Type','application/x-ndjson')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        try:
            for label,html in build(data):
                self.wfile.write((json.dumps([label,html])+'\n').encode())
                self.wfile.flush()
                if label!='Pronto':time.sleep(.28)
        except OSError:pass

if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8765),Local) as server:
        print('VZYN Eclipse • http://127.0.0.1:8765 • Ctrl+C para sair',flush=True)
        if '--no-browser' not in sys.argv:
            try:webbrowser.open('http://127.0.0.1:8765')
            except Exception:pass
        try:server.serve_forever()
        except KeyboardInterrupt:pass

