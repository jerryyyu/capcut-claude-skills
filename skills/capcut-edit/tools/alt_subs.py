import json,sys,copy,uuid,os,time
APPLY='--apply' in sys.argv
B=os.path.expanduser('~/Movies/CapCut/User Data/Projects/com.lveditor.draft')
def path(n):
    mid=json.load(open(f'{B}/{n}/Timelines/project.json'))['main_timeline_id']
    return f'{B}/{n}/Timelines/{mid}/draft_info.json', mid
def U(): return str(uuid.uuid4()).upper()
tp,_=path('1001'); T=json.load(open(tp))
tm={m['id']:m for m in T['materials']['texts']}
tseg=[s for s in T['tracks'][5]['segments']][0]; tmat=tm[tseg['material_id']]
tanim=[a for a in T['materials']['material_animations'] if a['id']==tseg['extra_material_refs'][0]][0]
# token-sequence fixes (lowercase tuple -> replacement)
LEAD_IN=200000  # no subtitle in the first 0.2 s (the creator's preference)
SUB_Y=-800/1920  # CapCut UI Y -800 (stored = UI px / canvas height 1920)
FIX={
 '1218':{('huachinango','tigre'):'leche de tigre',('queen',):'clean',('comfy',):'confit',('baked',):'big',('roe',):'roe',('berry',):'berry',('dulce',):'dulce'},
 '1218 (2)':{('tijuana',):'Tijuanita',('michoacan',):'Michoacán'},
 '1218 (7)':{('aeromexico',):'Aeroméxico',('skyteam',):'SkyTeam',('tang',):'tang'},
 '1209 (1)':{('hassan',):'Hasung',('automix',):'Atomix',('geranium',):'Geranium',('and','doya'):'nduja',('tang',):'tang'},
 '1218 (1)':{('bariya',):'birria',('testata',):'tostada'},
 '1218 (3)':{('chicharron',):'chicharrón'},
 '1218 (4)':{('chupa',):'Chilpa',('cracks',):'packs'},
 '1218 (6)':{('jenny',):'Jenni'},
'1214':{('mong','won'):'Mangwon'},
 '1001 (3)':{('scars',):"Scarr's",('hot','boy','slice'):'hotboi slice'},
 '1001 (8)':{('muno',):'Moono',('bossom',):'bossam',('nappa',):'napa',('kalbi','jim'):'galbi-jjim',('soba',):'sotbap',('bronzino',):'branzino',('dry','aged'):'dry aged'},
 '1001 (12)':{('l','a c'):'LIC'},
 '1001 (4)':{('patty',):'patty'},
 '1030':{('kado',):'Kettl',('chestnut',):'chestnut'},
 '1001 (10)':{('toraji',):'Toraji',('soaker',):'silkier',('soakier',):'silkier',('marble',):'marbled'},
 '0702 (2)':{('quesadilla',):'quesabirria',('crisp',):'crisped',('consomme',):'consommé'},
 '1030 (2)':{('sundale','north'):'Son Del North'},
 '1030 (3)':{('pizza','for','peace'):"Pizza 4P's"},
 '1030 (4)':{('cowogs',):"Kellogg's",('browns',):'browns'},
 '1102 (1)':{('ruben',):'Reuben',('rickey',):'rickey'},
 '1102 (2)':{('farnham',):'Flatiron',('flavour',):'flavor'},
 '1102 (3)':{('new','biani'):'Nubiani',('new biani',):'Nubiani',('punch','on'):'banchan',('punch on',):'banchan',('som',):'ssam',('tangerine',):'tangerine'},
 '1109':{('bodega\'s',):'bodegas',('chopped','cheese'):'chopped cheese',('caesar',):'caesar'},
 '0426 (1)':{('anxy',):'Anixi',('ketchup','curry'):'khachapuri',('stew','chickpeas'):'stewed chickpeas'},
 '1103 (2)':{('la',):'LIC',('striped','jack'):'striped jack',('foie','gras'):'foie gras',('ootoro',):'otoro',('five','wagyu'):'A5 wagyu',('makami',):'akami',('toro',):'toro',('warabi','mochi'):'warabi mochi'},
 '1103':{('hand','whisk'):'hand-whisked',('danish',):'danish'},
 '1103 (1)':{('python',):'paitan',('char','siu'):'char siu'},
 '1109 (1)':{("windy's",):"L'industrie",('industry',):"L'industrie",('pistachio','gelato'):'pistachio gelato'},
 '1109 (4)':{('dan','dan'):'dan dan',('cumin','lamb'):'cumin lamb',('salted','egg'):'salted egg'},
 '1109 (2)':{('maxi',):'Maxi',('fish','skin'):'fish skin',('star','anise'):'star anise'},
 '0815 (6)':{('fake',):'fig',('bea',):'Biwa',('furikadashi',):'foie gras dashi',('rosie',):'rosy',('a5',):'A5',('white','oak'):'white oak',('musk',):'musk',('chef','with'):'chef whisks',('sweet','corn'):'sweet corn',('pea','water'):'pea water'},
 '1117':{('black','seed'):'Black Seed',('your',):'their',('lc',):'LIC',('white','fish'):'whitefish',('smoked','salmon'):'smoked salmon',('cream','cheese'):'cream cheese',('fried','shallots'):'fried shallots'},
 '1117 (1)':{('l','a c'):'LIC',('mulberry',):'mulberry',('andoki',):'and enoki',('hot','pot'):'hot pot',('pork','bone'):'pork bone'},
 '1117 (2)':{('bao','house'):'Baohaus',('abercrombie',):'Iberico',('general','sauce'):"General Tso's",('wok','hei'):'wok hei',('snow','pea'):'snow pea'},
 '1117 (3)':{('wendy',):'Lady',('black','sesame'):'black sesame',('passion','fruit'):'passion fruit'},
 '1117 (4)':{('blister',):'blistered',('cherry','tomatoes'):'cherry tomatoes',('butter','chicken'):'butter chicken'},
 '1118':{('rolling',):'Rollin',('tater','tots'):'tater tots'},
 '1102':{('corn','wire'):'corn layer',('ube','latte'):'ube latte',('ube',):'ube'},
 '1102 (4)':{('lansingburg',):'Williamsburg',('doha','ice','blender'):'douhua einspanner'},
 '1101':{('juok',):'Joo Ok',('rainbow',):'rainbow',('handbooks',):'hanbok',('leaves',):'sleeves',('sugebi',):'sujebi',('punch','on'):'banchan',('punch on',):'banchan',('yakwa',):'yakgwa',('lettuce',):'medley',('fruit',):'root',('peanut',):'pine nut'},
 '1018 (11)':{('gangnam',):'Gangneung',('dongwa',):'Donghwa',('punch','on'):'banchan',('punch on',):'banchan',('soybeans','stew'):'soybean stew',('champon',):'jjamppong'},
 '1018 (10)':{('hwae',):'hwe',('socho',):'Sokcho',('punch','on'):'banchan',('punch on',):'banchan',('but','how'):'by how',('mix','in'):'mixed in',('fish','john'):'fish jeon',('hoy','potter'):'hwe platter',('choco','gochujang'):'chogochujang',('som',):'ssam'},
 '1018 (21)':{('fatter',):'fattier'},
 '1018 (2)':{('punchon',):'banchan'},
 '1018':{('korean','air','piping','pop'):'Korean Air bibimbap',('yakwa',):'yakgwa',('3','3','3'):'3-3-3',('hot','pocket'):'hot pocket'},
 '1018 (1)':{('kondom',):'Gangnam',('kanda',):'Gangnam',('punch','on'):'banchan',('pollock',):'pollock'},
 '1018 (5)':{('mong',):'Mangwon',('double','key'):'tteokbokki',('shikei',):'sikhye',('dak','gang','jeong'):'dakgangjeong'},
 '1018 (6)':{('itawon',):'Itaewon',('daehan',):'Daeheung',('makjang',):'makchang'},
 '1018 (7)':{('possum',):'bossam'},
 '1018 (8)':{('aid',):'ade'},
 '1018 (9)':{('gobchang',):'gopchang',('punch','on'):'banchan',('snappy','or'):'snappier'},
 '0802':{('jungsik',):'Jungsik',('chung','sik'):'Jungsik',('punch','on'):'banchan',('frog','raw'):'foie gras',('tartar',):'tartare',('with','o'):'with omija',('multi',):'malty',('jack',):'jack'},
 '1209':{('ucked',):'Tucked',('in','l','a c'):'in LIC',('stab',):'snap'},
 '1018 (3)':{('song','su'):'Seongsu',('shopping',):'shopping',('spree',):'spree',('champon',):'Jjamppong',('tang','su','yuk'):'tangsuyuk',('mandoo',):'mandu'},
 '0802 (1)':{('automix',):'Atomix',('shigay',):'sikhye',('sori',):'saury',('nurik',):'nuruk',('gras',):'gras'},
 '1030 (1)':{('hibiscus',):'highball',('john',):'jeon',('x','o','sauce'):'XO sauce',('x o','sauce'):'XO sauce',('mayo',):'mayo'},
}
# non-subtitle restyle: (match text, size, y or None)
LAYOUT={
 '0426 (1)':[('Layered Herb Bread',13,None),('hummus',13,None),('Whipped Ricotta',13,None),('Crispy Cauliflower',13,None),('Khachapuri',13,None),('Chicken kabob',13,None),('Kofta kabob',13,None),('Dubai Chocolate\nCheesecake',13,None),('Vegan Mediterranean',13,None),('Fire Roasted\nEggplant',13,None),('Merguez kabob',13,None),('🌟\nRecommend',13,None),('Chelsea NYC',13,None)],
 '1001 (3)':[('hotboi slice',13,None),('pepperoni',13,None),('🌟\nRecommend',13,None),('Pizza',13,0.192),('Lower East Side NYC',13,-0.193)],
 '1001 (8)':[('Korean',13,0.192),('Koreatown NYC',13,-0.193)],
 '1001 (12)':[('Long Island City NYC',13,-0.193)],
 '1030':[('Greenpoint NYC',13,-0.193),('Kabocha matcha latte',13,None),('Miso + cherry\nmatcha latte',13,None),('🌟\nRecommend',13,None)],
 '1001 (10)':[('Yakiniku',13,0.192),('Midtown NYC',13,-0.193)]+[(x,13,None) for x in ['a5 wagyu\nsirloin sushi','steak tartare','kimchi','sirloin','filet','beef tongue','lobster & scallop','rib finger','skirt','a5 wagyu\nshort rib','cold noodle soup','almond pudding','🌟🌟\nHighly Recommend']],
 '0702 (2)':[('chorizo nachos',13,None),('quesabirria',13,None),('🌟\nRecommend',13,None)],
 '1030 (2)':[('West Village NYC',13,None),('Carne asada\nburrito',13,None),('Bean & cheese\nburrito',13,None),('🌟\nRecommend',13,None)],
 '1030 (3)':[],
 '1030 (4)':[('Williamsburg NYC',13,-0.193),('Spicy melt',13,None),('California omelette',13,None),('Fries',13,None),('🌟\nRecommend',13,None)],
 '1030 (1)':[('NoMad NYC',13,-0.193),('DIY highball set',13,None),('Perilla oil noodles',13,None),('Crispy potato jeon',13,None),('Stuffed pepper\ntempura',13,None),('Fish dumplings\nin green curry',13,None),('🌟\nRecommend',13,None)],
 '1001 (4)':[('fried onion burger',13,None),('arnold palmer',13,None),('🌟\nRecommend',13,None),('SoHo NYC',13,-0.193)],
}
def u16(s): return len(s.encode('utf-16-le'))//2
def run(n):
    p,mid=path(n); D=json.load(open(p))
    global VEND
    VEND=max(s['target_timerange']['start']+s['target_timerange']['duration'] for t in D['tracks'] if t['type']=='video' for s in t['segments'])
    mats={m['id']:m for m in D['materials']['texts']}
    ti=[i for i,t in enumerate(D['tracks']) if t['type']=='text' and t['segments'] and mats[t['segments'][0]['material_id']].get('type')=='subtitle'][0]
    tr=D['tracks'][ti]
    words=[]
    for si,s in enumerate(tr['segments']):
        w=mats[s['material_id']]['words']; st=s['target_timerange']['start']
        for tx,a,b in zip(w['text'],w['start_time'],w['end_time']):
            if tx.strip(): words.append([tx.strip(),st+a*1000,st+b*1000,si])
    # fixes
    fx=FIX.get(n,{}); out=[];i=0
    while i<len(words):
        for k,v in sorted(fx.items(),key=lambda kv:-len(kv[0])):
            L=len(k)
            if tuple(x[0].lower() for x in words[i:i+L])==k:
                out.append([v,words[i][1],words[i+L-1][2],words[i][3]]); i+=L; break
        else:
            out.append(words[i]); i+=1
    words=out
    chunks=[];i=0
    while i<len(words):
        c=[words[i]]
        if i+1<len(words):
            a,b=words[i],words[i+1]
            if len(a[0].split())+len(b[0].split())<=2 and b[1]-a[2]<=250000 and a[3]==b[3]: c.append(b)
        chunks.append(c); i+=len(c)
    res=[]
    for k,c in enumerate(chunks):
        st=c[0][1]; end=c[-1][2]+600000
        if k+1<len(chunks): end=min(end,chunks[k+1][0][1])
        end=max(end,st+150000)
        if k+1==len(chunks): end=VEND  # last caption runs to the end of the last clip
        if st<LEAD_IN: st=LEAD_IN
        if end-st<150000: end=st+150000
        res.append((' '.join(x[0] for x in c),int(st),int(end-st)))
    print('==',n,len(res),'chunks:',' | '.join(r[0] for r in res))
    if not APPLY: return
    if os.system('pgrep -x CapCut >/dev/null')==0: sys.exit('CapCut is running - not writing '+n)
    old=tr['segments']; tri=old[0].get('track_render_index',ti)
    oldmat={s['material_id'] for s in old}; oldref={r for s in old for r in s['extra_material_refs']}
    D['materials']['texts']=[m for m in D['materials']['texts'] if m['id'] not in oldmat]
    D['materials']['material_animations']=[a for a in D['materials']['material_animations'] if a['id'] not in oldref]
    segs=[]
    for txt,st,du in res:
        m=copy.deepcopy(tmat); m['id']=U()
        c=json.loads(m['content']); c['text']=txt; c['styles'][0]['range']=[0,u16(txt)]
        m['content']=json.dumps(c,ensure_ascii=False,separators=(',',':'))
        a=copy.deepcopy(tanim); a['id']=U()
        s=copy.deepcopy(tseg); s['id']=U(); s['material_id']=m['id']; s['extra_material_refs']=[a['id']]
        s['target_timerange']={'start':st,'duration':du}; s['track_render_index']=tri; s['clip']['transform']['y']=SUB_Y
        D['materials']['texts'].append(m); D['materials']['material_animations'].append(a); segs.append(s)
    tr['segments']=segs; tr['flag']=0
    mats={m['id']:m for m in D['materials']['texts']}
    for t in D['tracks']:
        if t['type']!='text': continue
        for s in t['segments']:
            m=mats[s['material_id']]; c=json.loads(m['content'])
            for txt,sz,y in LAYOUT.get(n,[]):
                if c['text']==txt:
                    m['font_size']=float(sz)
                    for x in c['styles']: x['size']=sz
                    m['content']=json.dumps(c,ensure_ascii=False,separators=(',',':'))
                    if y is not None: s['clip']['transform']['y']=y
    raw=json.dumps(D,ensure_ascii=False,separators=(',',':'))
    d=f'{B}/{n}'
    for f in [f'{d}/draft_info.json',f'{d}/draft_info.json.bak',f'{d}/template-2.tmp',p,p+'.bak',os.path.dirname(p)+'/template-2.tmp']:
        if os.path.exists(f) or f.endswith('draft_info.json'): open(f,'w').write(raw)
    mp=f'{d}/draft_meta_info.json'; M=json.load(open(mp)); M['tm_draft_modified']=int(time.time()*1e6)
    open(mp,'w').write(json.dumps(M,ensure_ascii=False,separators=(',',':')))
    print('   written')
for n in [a for a in sys.argv[1:] if not a.startswith('--')]: run(n)
