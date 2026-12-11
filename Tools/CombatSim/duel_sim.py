import random, statistics as st, itertools, json, sys
SK={'skilled':dict(rt=0.27,sd=0.05,acc=0.95,parry_try=0.5,terr=0.05),
    'average':dict(rt=0.36,sd=0.08,acc=0.80,parry_try=0.2,terr=0.08),
    'new':dict(rt=0.45,sd=0.10,acc=0.65,parry_try=0.0,terr=0.12)}
def duel(cfg,skill,nen,rng):
    r,PW,BD,HF,UP=cfg['r'],cfg['pw'],cfg['bd'],cfg['hf'],cfg['up']; s=SK[skill]
    php=200.0; ahp=[400.0]*nen; nxt=[rng.uniform(0.5,2.0)+i*rng.uniform(0.6,1.6) for i in range(nen)]
    dodge=[0.0]*nen; wind=[(-1,-1)]*nen; t=0; p_next=rng.uniform(0.3,1.0); commit=-1; guard_busy=-1; free=False; tgt=0
    S=dict(inc=0,ok=0,par=0,hit=0,patt=0,land=0)
    alive=lambda i: ahp[i]>0
    while php>0 and any(alive(i) for i in range(nen)) and t<240:
        ai=min((i for i in range(nen) if alive(i)), key=lambda i:nxt[i])
        if nxt[ai]<=p_next:
            ta=nxt[ai]; t=ta; S['inc']+=1
            lead=max(0.3,rng.gauss(0.55,0.06))/r; imp=ta+lead; wind[ai]=(ta,imp)
            # max 2 enemies swing simultaneously (REBORN attackGroupSize/ring): defending only one at a time
            busy = guard_busy>ta
            if commit>imp or busy:
                php-=max(3,rng.gauss(9.8,1.8)); S['hit']+=1
            else:
                correct=rng.random()<s['acc']
                if rng.random()<s['parry_try']:
                    g=imp-rng.uniform(0.06,PW)+rng.gauss(0,s['terr'])
                    g=max(g,ta+0.03+max(0.12,rng.gauss(s['rt'],s['sd']))+0.06)
                else:
                    g=ta+0.03+max(0.12,rng.gauss(s['rt'],s['sd']))+0.06
                guard_busy=imp+0.25
                if correct and g<=imp-0.06:
                    if imp-g<=PW: S['par']+=1; S['ok']+=1; free=True; nxt[ai]=imp+1.3+rng.uniform(0.8,2.4); p_next=min(p_next,imp+0.15); continue
                    S['ok']+=1
                else:
                    php-=max(3,rng.gauss(9.8,1.8)); S['hit']+=1
            nxt[ai]=imp+max(0.2,1.67/r-lead)+rng.uniform(0.8,2.4)*(1+0.35*(nen-1))
        else:
            tp=p_next; t=tp; S['patt']+=1
            if not alive(tgt): tgt=next(i for i in range(nen) if alive(i))
            ln=rng.uniform(1.56,2.08); th=tp+HF*ln; commit=th; dmg=BD*(UP if rng.random()<0.25 else 1)
            if free or wind[tgt][0]<=th<wind[tgt][1]: ahp[tgt]-=dmg; S['land']+=1; free=False
            else:
                if th>=dodge[tgt] and rng.random()<0.3: dodge[tgt]=th+5
                elif rng.random()<0.3: pass
                else: ahp[tgt]-=dmg; S['land']+=1
            p_next=tp+0.7*ln+rng.uniform(0.25,0.9)
    S['win']=int(php>0 and not any(alive(i) for i in range(nen))); S['t']=t; S['hp']=max(0,php); return S
def run(cfg,skill,nen,n=500,seed=7):
    rng=random.Random(seed); R=[duel(cfg,skill,nen,rng) for _ in range(n)]
    inc=sum(x['inc'] for x in R) or 1
    return dict(win=st.mean(x['win'] for x in R), t=st.mean(x['t'] for x in R), ok=sum(x['ok'] for x in R)/inc, par=sum(x['par'] for x in R)/inc, hp=st.mean(x['hp'] for x in R))
cfgs={'CURRENT (r1.0 pw0.3 bd20 hf0.2)':dict(r=1.0,pw=0.3,bd=20,hf=0.2,up=1.0),
      'A r0.75 pw0.25 bd35 hf0.38 up1.5':dict(r=0.75,pw=0.25,bd=35,hf=0.38,up=1.5),
      'B r0.80 pw0.25 bd35 hf0.38 up1.5':dict(r=0.80,pw=0.25,bd=35,hf=0.38,up=1.5),
      'C r0.70 pw0.20 bd35 hf0.38 up1.5':dict(r=0.70,pw=0.20,bd=35,hf=0.38,up=1.5),
      'D r0.75 pw0.20 bd30 hf0.38 up1.5':dict(r=0.75,pw=0.20,bd=30,hf=0.38,up=1.5)}
for name,cfg in cfgs.items():
    print('==',name)
    for nen in (1,3):
        for sk in ('skilled','average','new'):
            v=run(cfg,sk,nen); print(f"  1v{nen} {sk:8s} win {v['win']*100:5.1f}%  len {v['t']:5.1f}s  defended {v['ok']*100:5.1f}% (parry {v['par']*100:4.1f}%)  hpLeft {v['hp']:5.1f}")
