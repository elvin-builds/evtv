import json,re,sys,time,urllib.parse
sys.argv=['x','0']
src=open('tools/stream_test.py').read().rsplit('main()',1)[0]
exec(compile(src,'s','exec'))
U="https://uycyyuuzyh.turknet.ercdn.net/nphindgytw/nowtv/nowtv.m3u8"
b,base=get(U); print("RUNNER MASTER",base); print(b.decode()[:1500])
m=best_variant(b.decode(),base); print("VARIANT",m)
for i in range(4):
    try:
        b2,base2=get(m); print("RUNNER MEDIA",base2); print(b2.decode()[:1200]); break
    except Exception as e: print(e)
def show(url,where,n=700):
    try:
        w,rs=az_get(url,where)
    except Exception as e:
        print("API",e, getattr(e,'read',lambda:b'')()[:200]); return None,None
    body=None
    for r in rs:
        x=r['result']; print("AZ",url[:140],r['probe']['network'],x.get('statusCode'),'trunc',x.get('truncated'),{k:v for k,v in (x.get('headers') or {}).items() if k.lower() in('location','content-type','server','content-length')},(x.get('rawBody') or '')[:n].replace('\n','\\n'))
        if x.get('statusCode')==200 and body is None: body=x.get('rawBody')
    return w,body
print("=== AZ turknet")
w,b=show(U,[{"country":"AZ","limit":1}])
if b:
    v=best_variant(b,U)
    for i in range(3):
        w2,b2=show(v,w,1500)
        if b2: break
    if b2:
        s=segments(b2,v); print(len(s),s[:2],s[-1])
        for q in (s[0][2],s[len(s)//2][2],s[-1][2]): show(q,w,80)
print("=== izone")
I="http://flussonic.izone.az:80/"
for u in [I+"trtbelgesel/index.m3u8",I+"medeniyyet/index.m3u8",I+"cbc/index.m3u8",I+"aztv/index.m3u8"]:
    show(u,[{"country":"AZ","limit":6}],200)
