"""Забирает цены «Азии» и «Глобуса» и пересобирает site/data.json."""
import json,os,re,sys,time,datetime,urllib.request
sys.path.insert(0,os.path.dirname(__file__))
import match, recipes, newyear, premium
ROOT=os.path.join(os.path.dirname(__file__),'..')
# kcal, protein, fat, carbs per 100 g (approximate reference values)
N={'steak':(220,19,16,0),'lamb':(230,17,18,0),'salmon':(180,20,11,0),'shrimp':(95,20,1.5,0),'parmesan':(390,36,27,3),'mozzarella':(280,22,21,2),'cream':(206,2.8,20,4),'olive':(899,0,99.9,0),'mushroom':(27,4.3,1,0.1),'avocado':(160,2,15,2),'duck':(200,19,14,0),'olives':(145,1,15,4),'mayo':(620,1,67,2),'sausage':(250,12,22,1.5),'peas':(70,5,.2,12),'corn':(85,3,1,17),'pickles':(16,.8,.1,2.3),'crab':(90,6,1,14),'herring':(220,16,17,0),'pineapple':(60,.3,.1,15),'caviar':(250,31,13,1),'whole':(190,18,13,0),'oat':(360,12,6,62),'buck':(330,12.6,3.3,62),'rice':(344,6.7,.7,79),'pasta':(350,11,1.3,72),'pearl':(320,9.3,1.1,67),'millet':(342,11.5,3.3,66),'lentil':(300,24,1.5,50),'pea':(300,23,1.6,49),'beans':(300,21,2,47),'flour':(340,10,1.1,73),'bread':(240,8,1.5,48),'lavash':(270,9,1,56),'chicken':(110,23,1.5,0),'thigh':(150,14,10,0),'mince':(250,17,20,0),'fish':(75,16,1,0),'tuna':(120,22,3,0),'egg':(70,6,5,.4),'milk':(58,3,3.2,4.7),'kefir':(50,3,2.5,4),'curd':(120,17,5,2),'sourcream':(206,2.8,20,3.2),'cheese':(350,24,28,0),'butter':(660,.8,72,1.3),'oil':(899,0,99.9,0),'potato':(77,2,.4,16),'onion':(41,1.4,0,8),'carrot':(35,1.3,.1,7),'cabbage':(28,1.8,.1,4.7),'beet':(42,1.5,.1,9),'tomato':(20,1,.2,3.7),'cucumber':(15,.8,.1,2.5),'pepper':(27,1.3,0,5),'greens':(40,3,.5,6),'garlic':(143,6.5,.5,30),'apple':(47,.4,.4,10),'banana':(95,1.5,.2,22),'mandarin':(40,.8,.2,8),'tpaste':(90,4.8,0,19),'sugar':(398,0,0,99.7),'salt':(0,0,0,0),'honey':(310,.8,0,80),'walnut':(650,15,65,7)}
PANTRY=['oil','salt','sugar','flour','honey','tpaste','garlic']

# пока своего снимка нет, показываем действительно похожее блюдо с пометкой
SIMILAR={'Суп с пшеном и курицей':'Куриный суп с лапшой','Перловый суп с курицей':'Куриный суп с лапшой','Суп с фрикадельками':'Куриный суп с лапшой',
'Борщ с курицей':'Щи из свежей капусты','Овощной суп':'Щи из свежей капусты','Суп из чечевицы':'Гороховый суп',
'Пшённая каша с маслом':'Рисовая каша с бананом','Каша перловая молочная':'Рисовая каша с бананом',
'Яичница с помидором и хлебом':'Шакшука','Смэш-тако на лаваше':'Лаваш с сыром и яйцом','Рулет из лаваша с крабовыми палочками':'Омлет в лаваше',
'Варёные яйца с бутербродом':'Фаршированные яйца','Творог с бананом и орехами':'Овсянка с яблоком и орехами',
'Запечённая курица с овощами':'Курица, запечённая целиком','Куриные бёдра в кефире':'Курица, запечённая целиком',
'Плов с курицей':'Плов праздничный с курицей'}

def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=90).read()
        except urllib.error.HTTPError as e:
            if e.code==404 or i==3: raise
        except Exception:
            if i==3: raise
        time.sleep(10*(i+1))

def state(page):
    sc=max(re.findall(r'<script[^>]*>(.*?)</script>',page,re.S),key=len).strip()
    return json.JSONDecoder().raw_decode(sc[sc.find('{'):])[0]

def globus():
    home=get('https://globus-online.kg/').decode()
    out={}
    for c in sorted(set(re.findall(r'/ru-kg/catalog/grocery/category/\w+',home))):
        for attempt in range(3):
            try:
                for p in state(get('https://globus-online.kg'+c).decode())['products']['regular']: out[p['id']]=p
                break
            except urllib.error.HTTPError as e: print('globus',c[-12:],e); break
            except Exception as e:  # магазин иногда отдаёт неполную страницу
                print('globus',c[-12:],e); time.sleep(20*(attempt+1))
        time.sleep(1.5)
    return list(out.values())

def main():
    asia=json.loads(get('https://asia.kg/corp/api/catalog'))['products']
    glob=globus()
    print('asia',len(asia),'globus',len(glob))
    if len(asia)<5000 or len(glob)<9000: sys.exit('Слишком мало товаров, старые цены оставлены')
    match.load(asia,glob)
    ing={}
    for k,(title,base,_,_) in match.I.items():
        s={}
        for st in('asia','globus'):
            best={}
            for x in match.find(st,k): best.setdefault(x[1],x)
            s[st]=[[x[3].replace('\xa0',' ').replace('\xad',''),x[1],round(x[2],2),1 if len(x)>4 and x[4] else 0,round(match.OLD.get((st,x[3]),0),2),match.IDS.get(x[3],'') if st=='globus' else ''] for x in sorted(best.values())[:5]]
        if s['asia'] or s['globus']: ing[k]={'t':title,'b':base,'n':N[k],'s':s}
    photos=json.load(open(os.path.join(ROOT,'photos.json'),encoding='utf-8'))
    rec=[]
    for r in recipes.load()+newyear.load()+premium.load():
        if any(k not in ing for k in r['i']): print('нет цены, блюдо скрыто:',r['n']); continue
        p=photos.get(r['n'])
        if not p:
            s=photos.get(SIMILAR.get(r['n']))
            if s: p=dict(s,similar=True)
        rec.append({'g':r.get('g'),'trend':r.get('trend',False),'lux':r.get('lux',False),'m':r['m'],'n':r['n'],'t':r['t'],'w':r['w'],'i':r['i'],'s':r['s'],'p':p})
    if len(rec)<40: sys.exit('Не хватает цен для блюд, старые данные оставлены')
    date=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=6))).strftime('%d.%m.%Y')
    with open(os.path.join(ROOT,'site','data.json'),'w',encoding='utf-8') as f:
        json.dump({'date':date,'ing':ing,'rec':rec,'pantry':PANTRY},f,ensure_ascii=False,separators=(',',':'))
    print('блюд',len(rec),'дата',date)
main()
