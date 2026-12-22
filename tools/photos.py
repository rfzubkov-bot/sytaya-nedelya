"""Скачивает с «Викисклада» свободные фото для блюд, у которых их ещё нет."""
import json,os,re,sys,time,hashlib,urllib.request,urllib.parse
sys.path.insert(0,os.path.dirname(__file__))
import recipes, newyear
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

def main():
    path=os.path.join(ROOT,'photos.json')
    have=json.load(open(path,encoding='utf-8'))
    start=time.time()
    skip=set(json.load(open(os.path.join(ROOT,'photos_skip.json'),encoding='utf-8')))
    os.makedirs(os.path.join(ROOT,'site','photos'),exist_ok=True)
    for r in newyear.load()+recipes.load():
        if r['n'] in have or time.time()-start>2400: continue
        w=BETTER.get(r['n'],r['q']).split(); r['q']=' '.join(w)
        try:
            found=[]
            for q in dict.fromkeys([r['q'],' '.join(w[:2]),w[0]]):
                found=[x for x in search(q) if x['imageinfo'][0]['descriptionurl'] not in skip]; time.sleep(8)
                if found: break
            if not found: continue
            ii=found[0]['imageinfo'][0]; m=ii['extmetadata']
            name=hashlib.md5(r['n'].encode()).hexdigest()[:10]+'.jpg'
            data=get(ii['thumburl'])
            open(os.path.join(ROOT,'site','photos',name),'wb').write(data)
            have[r['n']]={'file':name,'page':ii['descriptionurl'],'lic':m.get('LicenseShortName',{}).get('value',''),
                          'author':re.sub('<[^>]+>','',m.get('Artist',{}).get('value','')).strip()[:60]}
            json.dump(have,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
            print('фото:',r['n'],flush=True); time.sleep(3)
        except Exception as e: print('нет фото:',r['n'],e,flush=True)
main()
