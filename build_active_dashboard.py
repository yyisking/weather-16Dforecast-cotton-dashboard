"""Production active-season entry. The original five-country trace stays separate."""
from html import escape
import ast, calendar, json, math
from datetime import date, timedelta
from pathlib import Path
import build_public_dashboard as core

C=core.COTTON_ROOT
SITE=core.SITE_ROOT
CALENDAR_FILES = ('au_weather/pipelines/build_australia_national_theoretical_weather_stress_index_v0_3_physical_v1.py', 'au_weather/pipelines/build_australia_national_theoretical_weather_stress_index_v0_4_physical_v1.py', 'br_weather/pipelines/build_brazil_national_theoretical_weather_stress_index_v0_1_physical_v1.py', 'cn_xj_weather/pipelines/build_xinjiang_theoretical_weather_stress_index_v0_1.py', 'cn_xj_weather/pipelines/build_xinjiang_theoretical_weather_stress_index_v0_2_physical_v1.py', 'in_weather/pipelines/build_india_national_theoretical_weather_stress_index_v0_1_physical_v1.py', 'us_weather/pipelines/build_us_national_theoretical_weather_stress_index_v0_1_physical_v1.py')

COMPOSITE='five_region_production_weighted_weather_stress_display'
IDS={'china':'cn_xj','us':'us','brazil':'br','india':'in','australia':'au'}
def require(ok,why):
    if not ok:raise ValueError(why)
def literal(file,key):
    tree=ast.parse(file.read_text())
    n,=[n for n in tree.body if isinstance(n,(ast.Assign,ast.AnnAssign))
        and key in [getattr(a,'id',None) for a in getattr(n,'targets',[getattr(n,'target',None)])]]
    return ast.literal_eval(n.value)
def source(prefix,token):
    k,=[p for p in CALENDAR_FILES if p.startswith(prefix+'_weather/') and token in p]
    return C/k

def calendars():
    xj=literal(source('cn_xj','v0_1.py'),'STAGES')
    sub=literal(SITE/'build_public_dashboard.py','XINJIANG_SUBREGIONS')
    us=source('us','physical_v1.py')
    regimes=literal(us,'REGIME_POINTS')
    groups={p:g for g,ps in regimes.items() for p in ps}
    states={}
    for point in json.loads((C/'us_weather/meta.json').read_text())['points']:
        states.setdefault(point['state'],set()).add(groups[point['point_id']])
    stages=literal(us,'STAGE')
    br=literal(source('br','physical_v1.py'),'REGIMES')
    ind=literal(source('in','physical_v1.py'),'REGIMES')
    au=source('au','3_physical_v1.py')
    func,=[n for n in ast.parse(au.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='_stage']
    aus={m:ast.literal_eval(n.body[0].value) for n in func.body if isinstance(n,ast.If)
         for m in ast.literal_eval(n.test.comparators[0])}
    require(set(aus)==set(literal(au,'MONTH_WEIGHTS')),'AU stages')
    return dict(china={k:{s['model_group']:xj[s['model_group']]} for k,s in sub.items()},
        us={k:{g:{m:t[0] for m,t in stages[g].items()} for g in sorted(gs)} for k,gs in states.items()},
        brazil={k:{s['crop_system']:{m:t[0] for m,t in s['months'].items()}} for k,s in br.items()},
        india={k:{g:s['calendar']} for g,s in ind.items() for k in s['states']},
        australia={k:{'australian':aus} for k in literal(au,'EXPECTED_AOIS')})

WORDS={'vegetative':'营养生长','establishment_vegetative':'建苗至营养生长','flowering_boll_set':'开花结铃',
 'late_picking':'采摘后期','opening_picking':'吐絮采摘','vegetative_squaring_broad_proxy':'营养生长至现蕾',
 'late_picking_crop_termination':'末采收尾','late_harvest':'采收末期','late_harvest_proxy':'采收末期',
 'planting_establishment_broad_proxy':'播种建苗','flowering_boll_set_broad_proxy':'开花结铃','boll_opening_harvest_broad_proxy':'吐絮采收'}
WORDS.update({
    'boll_development':'棉铃发育','boll_development_opening':'棉铃发育至吐絮',
    'boll_development_opening_proxy':'棉铃发育至吐絮','boll_opening':'吐絮',
    'boll_opening_picking':'吐絮采摘','boll_opening_picking_proxy':'吐絮采摘',
    'boll_set':'结铃','boll_set_proxy':'结铃','emergence_seedling':'出苗至苗期',
    'flowering':'开花','flowering_proxy':'开花','picking_harvest':'采收',
    'planting_emergence':'播种至出苗','preplant_planting_mixed':'播前及播种',
    'seedling_squaring':'苗期至现蕾','square_early_flowering':'现蕾至初花',
    'boll_fill':'棉铃充实','boll_fill_cutout':'棉铃充实至生长封顶',
    'boll_fill_early_opening':'棉铃充实至初吐絮','boll_fill_opening':'棉铃充实至吐絮',
    'boll_opening_harvest':'吐絮采收','early_south_planting':'南部早播',
    'establishment_square':'建苗至现蕾','flowering_boll_fill':'开花至棉铃充实',
    'flowering_peak_boll_set':'开花至盛铃','harvest':'采收','late_south_harvest':'南部采收后期',
    'opening_harvest':'吐絮采收','peak_bloom_boll_set':'盛花结铃','planting':'播种',
    'planting_establishment':'播种建苗','southwest_planting':'西南部播种',
    'square_early_bloom':'现蕾至初花','squaring_early_bloom':'现蕾至初花',
    'squaring_flowering':'现蕾开花','vegetative_early_square':'营养生长至初蕾',
    'boll_fill_maturity':'棉铃充实至成熟','boll_fill_open_bolls':'棉铃充实至吐絮',
    'establishment':'建苗','harvest_tail':'采收收尾','maturity':'成熟',
    'maturity_harvest':'成熟采收','open_bolls_harvest':'吐絮采收','planting_start':'开始播种',
    'sowing_establishment':'播种建苗','vegetative_flowering':'营养生长至开花',
    'boll_development_maturity':'棉铃发育至成熟','boll_set_development':'结铃至棉铃发育',
    'monsoon_sowing':'季风期播种','monsoon_sowing_establishment':'季风期播种建苗',
    'square_flowering':'现蕾开花','vegetative_square':'营养生长至现蕾',
})
NAMES={'north':'北疆','south':'南疆','east':'东疆','southern_plains':'南部平原','texas_south_mixed':'德州南部混合作制',
 'mississippi_valley':'密西西比河谷','southeast':'东南部','mid_atlantic':'中大西洋沿岸','southwest_irrigated':'西南灌溉',
 'north_irrigated':'北部灌溉','central_rainfed_mixed':'中部雨养混合','south_monsoon_irrigation_mixed':'南部季风灌溉混合',
 'australian':'澳洲大区代理','second_crop_dominant_first_crop_mixture':'二季棉为主，首季份额待核实',
 'first_crop_rainfed_irrigated_mixture_unresolved':'首季棉，灌溉混合'}
def season(day,cal,regime):
    if not cal:return dict(status='unknown',text='状态待核实',season=None,stage=None)
    starts=[m for m in cal if (m-2)%12+1 not in cal]
    ends=[m for m in cal if m%12+1 not in cal]
    if len(starts)!=1 or len(ends)!=1:return dict(status='unknown',text='状态待核实',season=None,stage=None)
    a,b=starts[0],ends[0]
    year=day.year
    if a>b and day.month<=b:year-=1
    # Cotton sown early the next calendar year in MT belongs to Brazil's new cycle.
    second=regime.startswith('second_crop')
    if second and day.month>b:year+=1
    start=date(year,a,1)
    endyear=year+int(a>b)
    end=date(endyear,b,calendar.monthrange(endyear,b)[1])
    sy=year-int(second)
    label=str(sy) if sy==endyear else f'{sy}/{endyear%100:02}'
    stage=cal.get(day.month)
    status='active' if stage else 'before' if day<start else 'ended'
    text={'active':'作季进行中（'+WORDS.get(stage,stage or '')+'）','before':'作季未开始','ended':'作季已结束'}[status]
    return dict(status=status,stage=stage,text=text,season=label,start=str(start),end=str(end),
                system=NAMES.get(regime,'首季棉' if regime.startswith('first_crop') else regime))
def valid(x):
    return type(x) in (int,float) and math.isfinite(x) and 0<=x<=100
def combine(rows,day):
    require(len(rows)==len({x['id'] for x in rows}),'duplicate region')
    require(all(x['status'] in ('unknown','before','ended','active') for x in rows),'status')
    active=[x for x in rows if x['status']=='active']
    unknown=[x['id'] for x in rows if x['status']=='unknown']
    usable=[x for x in active if x['date']==str(day) and valid(x['score'])]
    missing=[x['id'] for x in active if x not in usable]
    ok=bool(active) and all(type(x['production']) in (float,int) and math.isfinite(x['production']) and x['production']>0 for x in active)
    total=sum(x['production'] for x in active) if ok else None
    used=sum(x['production'] for x in usable) if ok else None
    ref=sum(x['score']*x['production'] for x in usable)/used if used else None
    full=ref is not None and not missing and not unknown and all(x.get('complete',True) for x in active)
    weights={x['id']:x['production']/total for x in active} if ok else {}
    return dict(date=str(day),score=ref if full else None,partial_reference=None if full else ref,
                denominator=total,valid_production=used,coverage=used/total if ok else None,
                weights=weights,missing=missing,unknown=unknown,valid=[x['id'] for x in usable] if ok else [],
                scope=sorted([x['id'],x.get('signature','')] for x in active),
                status='活跃国家同日指数' if full else '部分覆盖参考' if ref is not None else
                '状态待核实' if unknown else '没有活跃区' if not active else '产量权重缺失' if not ok else '没有同日有效分')
def delta(now,prior):
    if (now['scope']!=prior['scope'] or now['weights']!=prior['weights'] or
        now['score'] is None or prior['score'] is None):return None
    return now['score']-prior['score']

def inspect(day,d,cal,production,previous=False):
    rows=[]
    for r in d['regions']:
        key=r['id']
        require(len(cal[key])==len(r['network_details']) and set(cal[key])=={x['id'] for x in r['network_details']},'network mapping '+key)
        children=[]; sig=[]; complete=True
        for x in r['network_details']:
            k=x['id']
            parts=[season(day,c,g) for g,c in cal[key][k].items()]
            active=[t for t in parts if t['status']=='active']
            state='unknown' if any(t['status']=='unknown' for t in parts) else 'active' if active else parts[0]['status']
            v=x['score'] if r['date']==str(day) else None
            if previous and active:
                m=d['subregion_seasonal'][key][k]['metrics']['score']
                md=day.strftime('%m-%d')
                v=None
                keys=m['day_keys']
                if md in keys:
                    for column in ('current_year','last_year'):
                        start=int(str(m[column+'_label'])[:4])
                        if start+int(md<keys[0])==day.year:
                            v=m[column][keys.index(md)]
                            break
            no_weight=key=='india' and x['production_weight_share'] is None
            if active and not no_weight:
                sig.extend([k,t['system'],t['season']] for t in active)
                if not valid(v):complete=False
            if state=='unknown':complete=False
            if state in ('ended','before'):v=None
            counted=bool(active and valid(v) and not no_weight and state!='unknown')
            reason=('状态待核实，暂不计入' if state=='unknown' else '不计入，处于评分窗外' if not active else
                '仅展示，邦产量未单列' if no_weight else '不计入，缺同日分' if not counted else '计入当地汇总')
            children.append(dict(id=k,name=x['name'],parts=parts,status=state,reason=reason,included=counted,score=v if active else None))
        statuses={x['status'] for x in children}
        status=next((t for t in ['active','unknown','before','ended'] if t in statuses),'unknown')
        at=r['date'] if not previous else str(day) if date.fromisoformat(r['date'])==day+timedelta(days=7) else None
        v=r['score_7d_ago'] if previous else r['score']
        rows.append(dict(id=key,name=r['name'],status=status,production=production.get(r['geography']),date=at,
                         score=v if status=='active' and at==str(day) and any(c['included'] for c in children) else None,complete=complete,signature=sorted(sig),
                         children=children,internal_coverage=r['production_weight_coverage'] if at==str(day) and status=='active' else None))
    return rows


def evaluate(d, day):
    """Assess the verified weather day, never the oldest or newest available score."""
    cal=calendars()
    require(d['official_report_month']=='September 2026','review USDA weight vintage')
    prod={x['geography']:x['production'] for x in d['supply']}
    require(len(d['regions'])==len(IDS),'duplicate or missing country')
    require(all(date.fromisoformat(r['date'])<=day for r in d['regions']),'future regional score')
    old=d[COMPOSITE]
    require(all(prod[w['geography']]==w['production_1000_480lb_bales'] for w in old['weights']),'weight vintage')
    regions=inspect(day,d,cal,prod)
    summary=combine(regions,day)
    prior=day-timedelta(days=7)
    previous={r['id']:r for r in inspect(prior,d,cal,prod,True)}
    last=combine(list(previous.values()),prior)
    for row in regions:
        k=row['id']
        row['weekly_contribution']=(row['score']-previous[k]['score'])*summary['weights'][k] if k in summary['valid'] and delta(summary,last) is not None else None
        row['included']=k in summary['valid']
        row['weight']=summary['weights'].get(k)
        row['reason']=('不计入 · 作季已结束' if row['status']=='ended' else '不计入 · 作季未开始' if row['status']=='before'
                       else '暂不计入 · 状态待核实' if row['status']=='unknown' else '缺少可靠产量' if row['weight'] is None
                       else '缺同日分，保留分母' if not row['included'] else '计入同日合成')
        row['contribution']=row['score']*row['weight'] if row['included'] else None
        row['subregion_summary']={k:sum(c['status']==k for c in row['children']) for k in ('active','ended','before','unknown')}
        row['subregion_summary']['included']=sum(c['included'] for c in row['children'])
    require({x['id'] for x in regions}==set(IDS),'country roster')
    require(d['impact_revision']=='physical_v1' and all(r['impact_revision']=='physical_v1' for r in d['regions']),'model revision')

    total=sum(r['production'] for r in regions) if all(r['production'] and r['production']>0 for r in regions) else None
    return dict(version='active_season_v1',summary=summary,prior=last,change=delta(summary,last),
        regions=regions,active_share=summary['denominator']/total if total and summary['denominator'] else None,
        interpretation='活跃国家同日加权，国内部分覆盖参考，非全部在田产量指数',
        calendar_basis='分区作制日历估计，未获同日实测进度确认',
        source='USDA FAS, Cotton: World Markets and Trade, September 2026, Table 05',
        weight_year='2026/27',unit='thousand 480-lb bales',
        legacy=dict(date=old['common_cutoff_date'],score=old['current_score']))

def percent(x):
    return f'{x:.2%}' if x is not None else '—'
def score(x):
    return f'{x:.2f}' if x is not None else '—'

def presentation(v):
    t=v['summary']
    old=v['legacy']
    prior=v['prior']
    sections={}
    table=''
    bars=''
    for row in v['regions']:
        k=row['id']
        parts=[s for c in row['children'] for s in c['parts']]
        relevant=[s for s in parts if s['status']==row['status']]
        stages='、'.join(dict.fromkeys(WORDS.get(p['stage'],p['stage']) for p in relevant if p.get('stage')))
        status='作季进行中（'+stages+'）' if stages else relevant[0]['text']
        label='、'.join(sorted({p['season'] for p in relevant if p.get('season')}))
        dates=[(p['start'],p['end']) for p in relevant if p.get('season')]
        span=f"{min(dates)[0]} 至 {max(b for a,b in dates)}" if dates else '日历待核实'
        num=row['subregion_summary']
        weight=percent(row['weight'])
        active=row['status']=='active'
        note=(f"计入 · 权重 {weight}" if row['included'] else row['reason'])
        badge=f'<div class="act-state {"in" if active else ""}"><b>{status}</b><small>{label} 作季 · 日历估计<br>{span}</small><strong>{note}</strong></div>'
        sub={}
        for c in row['children']:
            descriptions=[]
            for s in c['parts']:
                line=(f"{s['system']} · {s['season']} 作季<br>{s['start']} 至 {s['end']}" if s.get('season') else '日历待核实')
                descriptions.append(f"<b>{s['text']}</b><small>{line}</small>")
            sub[c['id']]='<div class="act-sub">'+''.join(descriptions)+f"<strong>{c['reason']}</strong></div>"
        archive=not active or row['date']!=t['date']
        archived_label='季末留档' if row['status']=='ended' else '历史留档'
        internal=(f"作季内 {num['active']} / {len(row['children'])} 区 · 计入 {num['included']} 区<br>{'新疆按田间点计分，面积仅作参考' if k=='china' else '有效产量占该国 '+percent(row['internal_coverage'])}"
                  if not archive else f"{archived_label} {row['date']} · 不参与当前合成")
        sections[k]=dict(badge=badge,sub=sub,active=not archive,archive=archived_label,internal=internal,reason=note,status=status,year=label)
        table+=f"""<tr><th>{escape(row['name'])}</th><td>{status}<br>{label} · {span}</td>
        <td>{format(row['production'],',') if row['production'] else '—'}</td><td>{score(row['score'])}</td><td>{weight}</td>
        <td>{score(row['contribution'])}</td><td>{row['reason']}</td></tr>"""
        if row['included']:
            bars+=f"""<div class="act-line"><span>{escape(row['name'])}</span>
            <span class="act-rail"><i style="width:{row['weight']*100}%"></i></span>
            <strong>{weight}</strong><span>{score(row['score'])} 分</span></div>"""
    change=f"{v['change']:+.2f} 分" if v['change'] is not None else '成分或有效覆盖变化，暂停比较'
    val=t['score'] if t['score'] is not None else t['partial_reference']
    prior_text=f"{prior['date']} 同组 {score(prior['score'])} 分。" if v['change'] is not None else ""
    active_count=sum(r['status']=='active' for r in v['regions'])
    brazil=next(r for r in v['regions'] if r['id']=='brazil')
    br_note=f"巴西当日有效州覆盖全国约 {percent(brazil['internal_coverage'])}，仍使用国家全年产量加权。" if brazil['included'] else ""
    mt=next(c for c in brazil['children'] if c['id']=='MT')
    if mt['status']=='before':br_note+='马托格罗索二季棉主窗口尚未开始，首季份额待核实。'
    total=f"{t['denominator']:,}" if t['denominator'] is not None else '—'
    drivers="　".join(f"{escape(r['name'])} {r['weekly_contribution']:+.2f}" for r in v['regions'] if r['weekly_contribution'] is not None)
    hero=f"""<section id="active-season">
    <div class="act-banner"><span>按活跃产区产量加权 · 作季按分区日历估计</span></div>
    <div class="act-grid"><div><div class="act-kicker">{t['date']}　·　{t['status']}</div>
    <h2>棉花天气不利影响指数</h2>
    <div class="act-score">{score(val)} <small>/ 100</small></div>
    <strong>同范围较 7 日前　{change}</strong>
    <p>{drivers}</p><p>{prior_text}分区变动按产量加权，受 14 日窗口移入、移出和资料修订影响。</p></div>
    <div class="act-allocation"><div class="act-head"><b>活跃国家产量权重</b><span>当日分数</span></div>{bars}
    <div class="act-base">同日有效 {len(t['valid'])} / {active_count} 个活跃国家　·　分母 {total} 千包<br>
    占原五区产量 {percent(v['active_share'])}　·　活跃国家权重覆盖 {percent(t['coverage'])}</div></div></div>
    <div class="act-note"><b>国家级加权 · 国内部分覆盖参考。</b> {br_note}印度泰米尔纳德邦缺独立产量，仅展示当地分。<br>
    分高表示潜在不利影响较强。低分不等于利好，分值不代表损失、减产率、概率或产量预测。</div>
    <details class="act-table"><summary>产量加权详情 · USDA 2026/27 年度</summary>
    <div class="act-scroll"><table><thead><tr><th>地区</th><th>估计阶段及窗口</th><th>产量（千包）</th><th>同日分</th><th>活跃权重</th><th>贡献分</th><th>是否计入</th></tr></thead><tbody>{table}</tbody></table></div>
    <p>USDA FAS《Cotton: World Markets and Trade》，2026 年 9 月 Table 05。每包 480 磅。活跃权重按该国年度产量除以活跃国家年度产量之和计算。中国天气由新疆代表。子区产量覆盖使用原地区各自统计，巴西 CONAB 2025/26、印度 DES 2024/25、澳洲 ABARES 2026/27，均不混入国家分母。</p>
    <p>跨年和混合作制在地区详情内分列。阶段按当地模型日历估计，尚无同日田间进度确认。未启用、缺分及权重待核实单列，真实零分参与。中亚仅展示天气异常度。切季日不把成分变化归因于天气。</p></details></section>"""
    return dict(hero=hero,sections=sections,legacy=f"旧五区共同日对照　{old['date']}　·　{score(old['score'])} 分　/　查看原季节图及历史回算",day=t['date'])


def build(day):
    manifest=core.latest_weather_manifest()
    require(manifest.get('status')=='success' and manifest['as_of_date_asia_shanghai']==str(day),'weather manifest date')
    require({x['region'] for x in manifest['regions']}=={'br','xj','us','in'} and
            all(x['latest_date']==str(day) for x in manifest['regions']) and
            manifest['au_central_overlay']['latest_date']==str(day),'weather inputs incomplete')
    payload=core.build()
    require(payload['central_asia_watch']['as_of_weather_date']==str(day),'stale weather')
    payload['active_season']=evaluate(payload,day)
    payload['active_view']=presentation(payload['active_season'])
    payload['global_weather_conclusion']='按当日活跃国家合成，五区共同日只供历史对照。'
    return payload

def write(day,root):
    data=(json.dumps(build(day),ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    for folder in (root,root/'dist'):
        (folder/'data.json').write_bytes(data)
    (root/'dist/index.html').write_bytes((root/'index.html').read_bytes())

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--as-of',type=date.fromisoformat,required=True)
    write(parser.parse_args().as_of,SITE)
