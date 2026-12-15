# Filtre l export complet de l etude (tools/export-maquette-v2.js) vers src/three/maquette-v2.json : facade A (a:*), dalles (com:*),
# interieurs des etages (in, in4), sous-sol et RDC (inss, inrdc), pieces. Compare avec l ancienne version.
# Usage : python -P tools/filtre_maquette_v2.py export.json src/three/maquette-v2.json nouvelle.json
import json,sys,collections
E=json.load(open(sys.argv[1],encoding='utf-8')); old=json.load(open(sys.argv[2],encoding='utf-8'))
keep=lambda t: t.startswith('a:') or t.startswith('com:') or t.split('_')[0] in ('in','in4','inss','inrdc','inmez')
boxes=[b for b in E['boxes'] if keep(b[0])]
x=E['extra']
out={'boxes':boxes,'rooms':x['ROOMS'],'zones':x['ZONES'],'f4rooms':x['F4R'],'f4zones':x['F4Z'],'lowrooms':x.get('LOWR',{})}
print(collections.Counter(b[0].split(':')[0] for b in boxes))
key=json.dumps
o=set(map(key,old['boxes'])); n=set(map(key,boxes))
print('retirées',len(o-n),'ajoutées',len(n-o))
print('f4 identiques', old['f4rooms']==out['f4rooms'], old['f4zones']==out['f4zones'])
print(collections.Counter(json.loads(k)[0] for k in o^n))
json.dump(out,open(sys.argv[3],'w',encoding='utf-8'),separators=(',',':'),ensure_ascii=False)
