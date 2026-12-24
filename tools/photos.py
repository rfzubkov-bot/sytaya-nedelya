"""Скачивает с «Викисклада» свободные фото для блюд, у которых их ещё нет."""
import json,os,re,sys,time,hashlib,urllib.request,urllib.parse
sys.path.insert(0,os.path.dirname(__file__))
import recipes, newyear, premium
ROOT=os.path.join(os.path.dirname(__file__),'..')
H={'User-Agent':'sytaya-nedelya/1.0 (https://github.com/rfzubkov-bot/sytaya-nedelya)'}
def get(url):
    for i in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code!=429 or i==4: raise
            time.sleep(min(max(int(e.headers.get('retry-after') or 0),10*(i+1)),120))
def search(q):
    p={'action':'query','format':'json','generator':'search','gsrsearch':q+' filetype:bitmap','gsrnamespace':6,'gsrlimit':5,
       'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':500}
    for i in range(4):
        d=json.loads(get('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)))
        if 'error' not in d: break
        if i==3: raise RuntimeError(d['error'].get('code'))
        time.sleep(30*2**i)
    return sorted(d.get('query',{}).get('pages',{}).values(),key=lambda x:x['index'])
# уточнённые запросы для блюд, где общий поиск находил не то или ничего
BETTER={'Плов с курицей':'pilaf chicken carrot','Плов праздничный с курицей':'uzbek plov','Борщ с курицей':'борщ','Жаркое с курицей':'chicken potato stew',
'Котлеты с макаронами':'котлеты макароны','Тефтели с гречкой':'тефтели','Фаршированный перец':'stuffed peppers','Ленивые голубцы':'golubtsy',
'Лагман по-домашнему':'lagman','Макароны по-флотски':'pasta minced meat','Винегрет с яйцом':'винегрет','Драники со сметаной':'draniki',
'Уха из минтая':'ukha','Гуляш с макаронами':'goulash pasta','Картофельное пюре с куриными бёдрами':'chicken drumsticks mashed potatoes',
'Куриные котлеты с пюре':'cutlet mashed potatoes','Творожная запеканка':'quark casserole','Картофельная запеканка с фаршем':'shepherd pie',
'Рыба в духовке под сыром':'baked fish cheese','Фаршированные яйца':'deviled eggs','Мясо по-французски с курицей':'chicken gratin tomato cheese',
'Паста с тунцом':'tuna pasta','Паста с курицей в сметане':'chicken alfredo pasta','Фруктовая тарелка с мандаринами':'mandarin oranges bowl',
'Молочный суп с вермишелью':'milk noodle soup','Гречка с молоком':'buckwheat milk','Тушёная капуста с курицей':'stewed cabbage meat'}

def openverse(q,skip):
    """Свободные фото из Openverse (в основном Flickr); лимит без ключа небольшой."""
    p={'q':q,'page_size':10,'license_type':'commercial','mature':'false','category':'photograph'}
    d=json.loads(get('https://api.openverse.org/v1/images/?'+urllib.parse.urlencode(p)))
    for x in d.get('results',[]):
        if x.get('foreign_landing_url') in skip: continue
        try: data=get('https://api.openverse.org/v1/images/%s/thumb/'%x['id'])
        except Exception: continue
        if data[:2]!=b'\xff\xd8' and data[:4]!=b'\x89PNG': continue
        return data,{'page':x['foreign_landing_url'],'author':(x.get('creator') or '')[:60],
                     'lic':'CC '+x.get('license','').upper()+' '+(x.get('license_version') or '')}

def commons(q,skip):
    w=q.split()
    for t in dict.fromkeys([q,' '.join(w[:2])]):
        found=[x for x in search(t) if x['imageinfo'][0]['descriptionurl'] not in skip]
        time.sleep(8)
        if not found: continue
        ii=found[0]['imageinfo'][0]; m=ii['extmetadata']
        return get(ii['thumburl']),{'page':ii['descriptionurl'],'lic':m.get('LicenseShortName',{}).get('value',''),
                                    'author':re.sub('<[^>]+>','',m.get('Artist',{}).get('value','')).strip()[:60]}

def main():
    path=os.path.join(ROOT,'photos.json')
    have=json.load(open(path,encoding='utf-8'))
    start=time.time()
    none=set(json.load(open(os.path.join(ROOT,'photos_none.json'),encoding='utf-8')))
    skip=set(json.load(open(os.path.join(ROOT,'photos_skip.json'),encoding='utf-8')))
    os.makedirs(os.path.join(ROOT,'site','photos'),exist_ok=True)
    for r in premium.load()+newyear.load()+recipes.load():
        if r['n'] in none or r['n'] in have or time.time()-start>1800: continue
        q=BETTER.get(r['n'],r['q'])
        for source in (openverse,commons):
            try:
                got=source(q,skip)
                if not got: continue
                data,info=got
                name=hashlib.md5((r['n']+info['page']).encode()).hexdigest()[:10]+'.jpg'
                open(os.path.join(ROOT,'site','photos',name),'wb').write(data)
                have[r['n']]=dict(info,file=name)
                json.dump(have,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
                print('фото:',r['n'],source.__name__,flush=True); time.sleep(4)
                break
            except Exception as e: print('нет фото:',r['n'],source.__name__,e,flush=True); time.sleep(4)
main()
