# 30 pengulangan per konfigurasi; 5 katalog (seed sama dengan benchmark.py), 6 kali jalan per katalog
import csv, random, statistics as st, time, tracemalloc, sys
import benchmark as b
UK=(4,6,8,10,12,14,16,20,24,32,48); out=csv.writer(open('bench_runs.csv','w'))
out.writerow(['data','jenis','algoritma','katalog','ulangan','ms','timeout','bobot'])
for label,gen,seed,extra in (('biasa',b.acak_katalog,11,0),('sulit',b.acak_katalog_sulit,13,250_000)):
    rng=random.Random(seed); stop=set()
    for n in UK:
        kats=[gen(rng,n) for _ in range(5)]
        for nama,f in b.ALGO:
            if nama in stop: continue
            for i,k in enumerate(kats):
                u=b.uang_untuk(k,.4)+extra
                try:
                    f(k,u,time.perf_counter()+2)   # warm-up
                    for r in range(6):
                        t=time.perf_counter(); w=f(k,u,t+2); dt=(time.perf_counter()-t)*1000
                        if dt>2000: raise b.TerlaluLambat
                        out.writerow([label,n,nama,i,r,f'{dt:.5f}',0,w])
                except b.TerlaluLambat:
                    out.writerow([label,n,nama,i,'','',1,'']); stop.add(nama); break
        print(label,n,flush=True)
# waktu terhadap anggaran, 16 jenis
kat=b.acak_katalog(random.Random(5),16)
for p in (.1,.25,.5,.75,1.0):
    u=b.uang_untuk(kat,p); b.dp_mod.KATALOG[:]=kat; S=len(b.dp_mod.hitung_dp(u,u))
    for nama,f in b.ALGO:
        if nama=='Brute Force': continue
        f(kat,u,time.perf_counter()+2)
        for r in range(30):
            t=time.perf_counter(); w=f(kat,u,t+2); out.writerow([f'anggaran{int(p*100)}',S,nama,0,r,f'{(time.perf_counter()-t)*1000:.5f}',0,w])
# mutu Greedy, 300 skenario
rng=random.Random(2026); gap=[]
for _ in range(300):
    kat=b.acak_katalog(rng,rng.randint(3,6)); u=b.uang_untuk(kat,rng.uniform(.1,.9))
    o=b.brute_force(kat,u,float('inf')); g=b.greedy(kat,u,0)
    gap.append(0 if o==0 else (o-g)/o*100)
q=st.quantiles(gap,n=100,method='inclusive')
print('gap n_sub',sum(x>0 for x in gap),'mean',st.mean(gap),'median',st.median(gap),'sd',st.stdev(gap),'p75',q[74],'p90',q[89],'p95',q[94],'max',max(gap))
# memori puncak DP vs Greedy
for n in (16,48):
    kat=b.acak_katalog(random.Random(11),n); u=b.uang_untuk(kat,.4)
    for nama,f in b.ALGO:
        if nama in('Dynamic Prog.','Greedy'):
            tracemalloc.start(); f(kat,u,0); print('mem',n,nama,tracemalloc.get_traced_memory()[1]/1024,'KiB'); tracemalloc.stop()
