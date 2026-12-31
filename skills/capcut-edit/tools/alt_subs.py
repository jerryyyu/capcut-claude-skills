"""alt_subs.py "<draft>" ["<draft>" ...] [--apply] — 2-word TikTok subtitles from CapCut's auto-captions.
Fix mishearings per draft in FIX and restyle that draft's other text in LAYOUT."""

from __future__ import annotations

import sys
from typing import NamedTuple, Optional

from draftlib import (
    Draft, Index, Track, add_segment, clone, end, index, is_subtitle, load, refs_of, save, segments, set_size,
    set_text, start, text_of, tracks,
)  # fmt: skip

LEAD_IN = 200_000  # no subtitle in the first 0.2 s
SHORTEST = 150_000
SUB_Y = -800 / 1920  # CapCut UI Y -800 (stored = UI px / canvas height 1920)

# fmt: off
# token-sequence fixes (lowercase tuple -> replacement)
FIX: dict[str, dict[tuple[str, ...], str]] = {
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
Restyle = tuple[str, int, Optional[float]]  # match text, size, y


def _size_13(*texts: str) -> list[Restyle]:
    return [(text, 13, None) for text in texts]


# non-subtitle restyle
LAYOUT: dict[str, list[Restyle]] = {
 '0426 (1)':[('Layered Herb Bread',13,None),('hummus',13,None),('Whipped Ricotta',13,None),('Crispy Cauliflower',13,None),('Khachapuri',13,None),('Chicken kabob',13,None),('Kofta kabob',13,None),('Dubai Chocolate\nCheesecake',13,None),('Vegan Mediterranean',13,None),('Fire Roasted\nEggplant',13,None),('Merguez kabob',13,None),('🌟\nRecommend',13,None),('Chelsea NYC',13,None)],
 '1001 (3)':[('hotboi slice',13,None),('pepperoni',13,None),('🌟\nRecommend',13,None),('Pizza',13,0.192),('Lower East Side NYC',13,-0.193)],
 '1001 (8)':[('Korean',13,0.192),('Koreatown NYC',13,-0.193)],
 '1001 (12)':[('Long Island City NYC',13,-0.193)],
 '1030':[('Greenpoint NYC',13,-0.193),('Kabocha matcha latte',13,None),('Miso + cherry\nmatcha latte',13,None),('🌟\nRecommend',13,None)],
 '1001 (10)':[('Yakiniku',13,0.192),('Midtown NYC',13,-0.193),*_size_13('a5 wagyu\nsirloin sushi','steak tartare','kimchi','sirloin','filet','beef tongue','lobster & scallop','rib finger','skirt','a5 wagyu\nshort rib','cold noodle soup','almond pudding','🌟🌟\nHighly Recommend')],
 '0702 (2)':[('chorizo nachos',13,None),('quesabirria',13,None),('🌟\nRecommend',13,None)],
 '1030 (2)':[('West Village NYC',13,None),('Carne asada\nburrito',13,None),('Bean & cheese\nburrito',13,None),('🌟\nRecommend',13,None)],
 '1030 (3)':[],
 '1030 (4)':[('Williamsburg NYC',13,-0.193),('Spicy melt',13,None),('California omelette',13,None),('Fries',13,None),('🌟\nRecommend',13,None)],
 '1030 (1)':[('NoMad NYC',13,-0.193),('DIY highball set',13,None),('Perilla oil noodles',13,None),('Crispy potato jeon',13,None),('Stuffed pepper\ntempura',13,None),('Fish dumplings\nin green curry',13,None),('🌟\nRecommend',13,None)],
 '1001 (4)':[('fried onion burger',13,None),('arnold palmer',13,None),('🌟\nRecommend',13,None),('SoHo NYC',13,-0.193)],
}
# fmt: on


class Word(NamedTuple):
    text: str
    start: int
    end: int
    caption: int  # which auto-caption it came from


def spoken_words(idx: Index, track: Track) -> list[Word]:
    words: list[Word] = []
    for i, s in enumerate(track["segments"]):
        w = idx[s["material_id"]].material["words"]
        timed = zip(w["text"], w["start_time"], w["end_time"])
        words += [Word(t.strip(), start(s) + a * 1000, start(s) + b * 1000, i) for t, a, b in timed if t.strip()]
    return words


def fix_mishearings(words: list[Word], fixes: dict[tuple[str, ...], str]) -> list[Word]:
    longest_first = sorted(fixes.items(), key=lambda fix: -len(fix[0]))
    out: list[Word] = []
    while words:
        heard = [w.text.lower() for w in words]
        size, text = next(((len(k), v) for k, v in longest_first if tuple(heard[: len(k)]) == k), (1, words[0].text))
        out.append(Word(text, words[0].start, words[size - 1].end, words[0].caption))
        words = words[size:]
    return out


def pair_up(words: list[Word]) -> list[Word]:
    """Join neighbours from one auto-caption that make at most two words with no pause between."""
    out: list[Word] = []
    joinable = False
    for w in words:
        if (
            joinable
            and len(out[-1].text.split()) + len(w.text.split()) <= 2
            and w.start - out[-1].end <= 250_000
            and w.caption == out[-1].caption
        ):
            out[-1] = Word(f"{out[-1].text} {w.text}", out[-1].start, w.end, w.caption)
            joinable = False
        else:
            out.append(w)
            joinable = True
    return out


def on_screen(chunks: list[Word], video_end: int) -> list[Word]:
    """Hold each chunk 0.6 s or until the next one; the last runs to the end of the last clip."""
    ends = [min(c.end + 600_000, following.start) for c, following in zip(chunks, chunks[1:])] + [video_end]
    out: list[Word] = []
    for c, until in zip(chunks, ends):
        at = max(c.start, LEAD_IN)
        out.append(Word(c.text, at, max(until, at + SHORTEST), c.caption))
    return out


def replace_subtitles(draft: Draft, track: Track, chunks: list[Word]) -> None:
    donor, _ = load("1001")
    template = donor["tracks"][5]["segments"][0]
    template["extra_material_refs"] = template["extra_material_refs"][:1]  # its text animation
    donor_idx = index(donor)
    old = track["segments"]
    layer = old[0].get("track_render_index", draft["tracks"].index(track))
    unused = {s["material_id"] for s in old} | {r for s in old for r in refs_of(s)}
    for category in ("texts", "material_animations"):
        draft["materials"][category] = [m for m in draft["materials"][category] if m["id"] not in unused]
    track["segments"] = []
    track["flag"] = 0
    for chunk in chunks:
        seg, material = clone(template, donor_idx, draft)
        set_text(material, chunk.text)
        seg["target_timerange"] = {"start": chunk.start, "duration": chunk.end - chunk.start}
        seg["track_render_index"] = layer
        seg["clip"]["transform"]["y"] = SUB_Y
        add_segment(track, seg)


def restyle(draft: Draft, layout: list[Restyle]) -> None:
    idx = index(draft)
    by_text = {text: (size, y) for text, size, y in layout}
    for s in segments(draft, "text"):
        size, y = by_text.get(text_of(idx, s) or "", (None, None))
        if size is not None:
            set_size(idx[s["material_id"]].material, size)
        if y is not None:
            s["clip"]["transform"]["y"] = y


def run(name: str, *, apply: bool) -> None:
    draft, _ = load(name)
    idx = index(draft)
    track = next(t for t in tracks(draft, "text") if t["segments"] and is_subtitle(idx, t["segments"][0]))
    words = fix_mishearings(spoken_words(idx, track), FIX.get(name, {}))
    chunks = on_screen(pair_up(words), max(map(end, segments(draft, "video"))))
    print("==", name, len(chunks), "chunks:", " | ".join(c.text for c in chunks))
    if apply:
        replace_subtitles(draft, track, chunks)
        restyle(draft, LAYOUT.get(name, []))
        save(name, draft)
        print("   written")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            run(arg, apply="--apply" in sys.argv)
