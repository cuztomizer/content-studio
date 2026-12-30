const fmt = n => (n===null||n===undefined) ? '—' : Number(n).toLocaleString('en-US');
const esc = s => String(s??'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const STATIONS = {'channel-and-profile-setup':'Channel & Profile Setup','script-and-story':'1 · Script & Story','visuals-and-animation':'2 · Visuals & Animation','audio-and-lip-sync':'3 · Audio & Lip-Sync','assembly-and-qa':'4 · Assembly & QA'};
const COLORS = ['#7c5cff','#22d3ee','#f59e0b','#64748b','#ec4899','#10b981','#f43f5e','#a3e635'];
let D, E=null, H=null, CAL=null, charts=[], sortKey='published', sortDir='desc', skillStation='', evalFilter='all';
const DAILY_TARGET_FALLBACK={shorts:2,long_form:1};
const SHORTS_CURRENT=10000000, SHORTS_FEB=20000000, WATCH_CURRENT=4000, WATCH_FEB=8000, SUBS_TARGET=1000;
let yppMode='current';
try{yppMode=localStorage.getItem('cs-ypp-threshold')||'current'}catch(e){}
if(yppMode!=='feb2027') yppMode='current';

const themeBtn = document.getElementById('themeBtn');
function applyTheme(t){document.documentElement.dataset.theme=t; if(themeBtn) themeBtn.textContent = t==='dark'?'☀ Light':'🌙 Dark'; try{localStorage.setItem('cs-theme',t)}catch(e){} drawCharts(); if(D) renderAnalytics();}
if(themeBtn) themeBtn.onclick=()=>applyTheme(document.documentElement.dataset.theme==='dark'?'light':'dark');
const navBtn=document.getElementById('navBtn');
if(navBtn) navBtn.onclick=()=>{const nav=document.getElementById('siteNav'); const open=nav.classList.toggle('open'); navBtn.setAttribute('aria-expanded', open?'true':'false');};

function yppTargets(){
  const feb=yppMode==='feb2027';
  return {shorts:feb?SHORTS_FEB:SHORTS_CURRENT, hours:feb?WATCH_FEB:WATCH_CURRENT, pace:(feb?SHORTS_FEB:SHORTS_CURRENT)/90, label:feb?'Feb 2027':'Current'};
}
function syncYppUi(){
  document.querySelectorAll('.ypp-toggle button').forEach(btn=>btn.classList.toggle('on', btn.dataset.ypp===yppMode));
  const head=document.getElementById('yppHead');
  if(head){const t=yppTargets(); head.textContent=t.label+' · '+fmt(t.shorts)+' Shorts / '+fmt(t.hours)+'h';}
}
function setYppMode(mode){
  yppMode=mode==='feb2027'?'feb2027':'current';
  try{localStorage.setItem('cs-ypp-threshold',yppMode)}catch(e){}
  syncYppUi();
  if(D){renderMonetization(); drawCharts();}
}
document.querySelectorAll('.ypp-toggle button').forEach(btn=>btn.onclick=()=>setYppMode(btn.dataset.ypp));
syncYppUi();

Promise.all([
  fetch('data.json',{cache:'no-store'}).then(r=>r.json()),
  fetch('evals.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null),
  fetch('history.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null),
  fetch('calendar.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null)
]).then(([d,evals,hist,cal])=>{D=d;E=evals;H=hist;CAL=cal;render();
  let t='dark';try{t=localStorage.getItem('cs-theme')||'dark'}catch(e){}
  applyTheme(t);
  setupAnalytics();
  applyChannelHash();
  setInterval(()=>{
    const el=document.getElementById('monCountdown');
    if(!el || !D || !D.monetization) return;
    el.textContent=countdownParts(D.monetization.threshold_date||'2027-02-01').label;
  }, 60000);
}).catch(e=>{const el=document.getElementById('kpis')||document.getElementById('todayBoard')||document.querySelector('main'); if(el) el.textContent='Could not load data.json';});

const MON_SUBS_TARGET=1000;
const monPct = (n, digits) => (n===null||n===undefined)?'—':Number(n).toFixed(digits==null?(Number(n)<1?3:1):digits)+'%';
const monBar = (pct, na) => {
  const raw = na||pct===null||pct===undefined ? 0 : Math.max(0, Math.min(100, Number(pct)));
  const width = raw>0 && raw<1.5 ? 1.5 : raw;
  return '<div class="mbar'+(na?' na':'')+'"><i style="width:'+width+'%"></i></div>';
};
function countdownParts(targetIso){
  const target=new Date(targetIso+'T00:00:00-05:00').getTime();
  const diff=Math.max(0, target-Date.now());
  const days=Math.floor(diff/86400000), hours=Math.floor((diff%86400000)/3600000);
  return {days, hours, label: days+'d '+hours+'h'};
}
function goalPct(current, target){
  if(current===null||current===undefined||!target) return null;
  return Math.min(100, 100*Number(current)/Number(target));
}
function goalRemain(current, target){
  if(current===null||current===undefined) return null;
  return Math.max(0, Number(target)-Number(current));
}
function ringSvg(pct, size){
  const p=Math.max(0, Math.min(100, Number(pct)||0));
  const r=15.5, c=2*Math.PI*r, dash=(p/100)*c;
  return '<svg class="ring" viewBox="0 0 36 36" width="'+(size||52)+'" height="'+(size||52)+'" aria-hidden="true"><circle cx="18" cy="18" r="'+r+'" fill="none" stroke="var(--panel2)" stroke-width="3.2"></circle><circle cx="18" cy="18" r="'+r+'" fill="none" stroke="var(--accent2)" stroke-width="3.2" stroke-linecap="round" stroke-dasharray="'+dash.toFixed(2)+' '+c.toFixed(2)+'" transform="rotate(-90 18 18)"></circle></svg>';
}
function renderMonetization(){
  const M=D.monetization;
  const basis=document.getElementById('monBasis');
  const summary=document.getElementById('monSummary');
  const grid=document.getElementById('monChannels');
  const rings=document.getElementById('yppRings');
  syncYppUi();
  if(!grid) return;
  if(!M || !Array.isArray(M.channels) || !M.channels.length){
    if(basis) basis.innerHTML='Waiting for the next refresh.';
    if(summary) summary.innerHTML=''; grid.innerHTML=''; if(rings) rings.innerHTML='';
    return;
  }
  const T=yppTargets();
  const cd=countdownParts(M.threshold_date||'2027-02-01');
  const closestSubs=M.closest_to_subscribers;
  const closestViews=[...M.channels].filter(ch=>typeof ch.rolling_90d_shorts_views==='number').sort((a,b)=>b.rolling_90d_shorts_views-a.rolling_90d_shorts_views)[0];
  const closestPct=closestViews?goalPct(closestViews.rolling_90d_shorts_views, T.shorts):null;
  if(summary) summary.innerHTML=[
    ['Feb 1, 2027', '<span id="monCountdown">'+esc(cd.label)+'</span>', fmt(SHORTS_FEB)+' / '+fmt(WATCH_FEB)+'h'],
    ['Closest subs', closestSubs?esc(closestSubs.name):'—', closestSubs?(fmt(closestSubs.subscribers)+' · '+monPct(closestSubs.pct,1)):'—'],
    ['Closest Shorts', closestViews?esc(closestViews.name):'—', closestViews?(fmt(closestViews.rolling_90d_shorts_views)+' · '+monPct(closestPct)):'—'],
  ].map(([l,v,s])=>'<div class="kpi"><div class="l">'+l+'</div><div class="v">'+v+'</div><div class="s">'+s+'</div></div>').join('');

  if(rings){
    rings.innerHTML=M.channels.map(ch=>{
      const viewsPct=goalPct(ch.rolling_90d_shorts_views, T.shorts);
      return '<div class="ringcard">'+ringSvg(viewsPct,84)+'<b>'+monPct(viewsPct)+'</b><span>'+esc(ch.name)+'</span></div>';
    }).join('');
  }

  grid.innerHTML=M.channels.map(ch=>{
    const subsHidden = ch.subscribers===null||ch.subscribers===undefined;
    const subsNow = subsHidden ? '—' : fmt(ch.subscribers);
    const subsPct = subsHidden ? null : goalPct(ch.subscribers, SUBS_TARGET);
    const subsRemain = subsHidden ? 'hidden' : fmt(goalRemain(ch.subscribers, SUBS_TARGET))+' left';
    const views=ch.rolling_90d_shorts_views;
    const viewsPct=goalPct(views, T.shorts);
    const viewsRemain=goalRemain(views, T.shorts);
    const avgNum = ch.avg_views_per_day;
    const avg = avgNum===null||avgNum===undefined?'—':fmt(Math.round(avgNum));
    const windowDays = ch.active_window_days===null||ch.active_window_days===undefined?'—':ch.active_window_days;
    const paceStatus = avgNum===null||avgNum===undefined ? '' : (avgNum>=T.pace?'ahead':'behind');
    const paceLabel = paceStatus==='ahead'?'Ahead of required pace':(paceStatus==='behind'?'Behind required pace':'Pace unavailable');
    const wh=ch.watch_hours||{};
    const whNa = wh.hours===null||wh.hours===undefined;
    const whDisplay = wh.display || (whNa?'N/A — public API':'0h');
    const whAnalytics = wh.source==='YouTube Analytics API';
    const whSource = whAnalytics
      ? 'YouTube Analytics API · rolling 365-day long-form'
      : (whNa ? 'N/A — public API' : 'Public YouTube pages');
    const whPct = whNa ? null : goalPct(wh.hours, T.hours);
    const whRemain = whNa ? null : goalRemain(wh.hours, T.hours);
    const live=D.channels.find(c=>c.slug===ch.slug)||ch;
    return '<div class="card mon-card"><div style="display:flex;justify-content:space-between;gap:8px;align-items:start"><div><h3>'+esc(ch.name)+'</h3><div class="handle">'+esc(ch.handle||'')+'</div></div>'+postingBadge(live)+'</div>'
      +'<div class="mon-goal"><div class="goal-head">'+ringSvg(subsPct)+'<div class="grow"><h4>Subscribers</h4>'
      +'<div class="mon-row"><span>'+subsNow+' / '+fmt(SUBS_TARGET)+'</span><b>'+monPct(subsPct,1)+'</b></div>'
      +monBar(subsPct, subsHidden)
      +'<div class="mon-meta"><span>'+subsRemain+'</span></div></div></div></div>'
      +'<div class="mon-goal"><div class="goal-head">'+ringSvg(viewsPct)+'<div class="grow"><h4>90-day Shorts views</h4>'
      +'<div class="mon-row"><span>'+fmt(views)+' / '+fmt(T.shorts)+'</span><b>'+monPct(viewsPct)+'</b></div>'
      +monBar(viewsPct, false)
      +'<div class="mon-meta"><span>'+fmt(viewsRemain)+' left</span><span>'+esc(T.label)+'</span></div>'
      +'<div class="pace '+paceStatus+'"><span class="dot"></span><span>'+paceLabel+' · '+avg+'/day vs '+fmt(Math.round(T.pace))+'</span></div></div></div></div>'
      +'<div class="mon-goal"><div class="goal-head">'+ringSvg(whPct)+'<div class="grow"><h4>Watch hours</h4>'
      +'<div class="mon-row"><span>'+esc(whDisplay)+' / '+fmt(T.hours)+'h</span><b>'+(whNa?'—':monPct(whPct))+'</b></div>'
      +monBar(whPct, whNa)
      +'<div class="mon-meta"><span>'+(whNa?'—':(fmt(whRemain)+'h left'))+'</span><span>'+(wh.long_form_uploads||0)+' long-form</span></div>'
      +'<span class="wh-source">'+esc(whSource)+'</span></div></div></div>'
      +'<div class="links">'+(ch.url?'<a href="'+ch.url+'" target="_blank" rel="noopener">YouTube ↗</a>':'')+'<a class="ch-link" href="#channel/'+esc(ch.slug)+'">Charts</a></div>'
      +'</div>';
  }).join('');
}

const money = n => {
  if(n===null||n===undefined) return '—';
  const v=Number(n);
  const digits = Math.abs(v)>0 && Math.abs(v)<0.01 ? 4 : 2;
  return '$'+v.toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
};
const rangeMoney = (band, digits) => {
  if(!band || band.low===null || band.low===undefined) return '—';
  const fmtBand = n => '$'+Number(n).toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  return fmtBand(band.low)+'–'+fmtBand(band.high);
};
const rangeUsd = band => rangeMoney(band, 2);
const rangeUsdRate = band => {
  if(!band || band.low===null || band.low===undefined) return '—';
  const hi=Math.max(Math.abs(Number(band.low)||0), Math.abs(Number(band.high)||0));
  return rangeMoney(band, hi>0 && hi<1 ? 4 : 2);
};
const dailyViewsLabel = daily => {
  if(!daily) return 'Daily views basis unavailable';
  const shorts=daily.daily_views_shorts;
  const longForm=daily.daily_views_long_form;
  const windowDays=daily.window_days;
  const views=(shorts===null||shorts===undefined?'—':fmt(shorts))+' Shorts views/day · '+(longForm===null||longForm===undefined?'—':fmt(longForm))+' long-form views/day';
  if(windowDays===null||windowDays===undefined) return views+' · per-channel windows';
  return views+' · '+fmt(windowDays)+'-day window';
};
function renderRevenue(){
  const R=D.revenue;
  const basis=document.getElementById('revBasis');
  const summary=document.getElementById('revSummary');
  const grid=document.getElementById('revChannels');
  const sectorNote=document.getElementById('revSectorNote');
  const sectorBody=document.querySelector('#sectorTable tbody');
  if(!R || !Array.isArray(R.channels) || !R.channels.length){
    basis.innerHTML='<b>RPM, CPM &amp; Revenue:</b> waiting for the next public YouTube refresh to compute benchmark projections.';
    summary.innerHTML=''; grid.innerHTML=''; sectorNote.innerHTML=''; sectorBody.innerHTML='';
    return;
  }
  if(basis) basis.innerHTML='';
  const sum=R.summary||{};
  const projected=sum.projected_revenue_usd||{};
  const daily=sum.projected_daily_revenue_usd||{};
  const monthly=sum.projected_monthly_revenue_usd||{};
  summary.innerHTML=[
    ['Projected Revenue / Day', rangeUsdRate(daily), daily.label||'Per day (projected)', true],
    ['30-Day Run-Rate', rangeUsdRate(monthly), monthly.label||'30-day run-rate (projected)', true],
    ['Lifetime Projected (Cumulative)', rangeUsd(projected), projected.label||'Lifetime cumulative (benchmark)', false],
    ['Actual YouTube Studio', esc(sum.actual_studio_display||'null / Pre-monetization'), 'Pre-monetization', false],
    ['Pre-monetization', fmt(sum.pre_monetization_channels)+' / '+fmt(sum.youtube_channels), 'channels', false],
  ].map(([l,v,s,featured])=>'<div class="kpi'+(featured?' featured':'')+'"><div class="l">'+l+'</div><div class="v">'+v+'</div><div class="s">'+s+'</div></div>').join('');

  grid.innerHTML=R.channels.map(ch=>{
    const live=D.channels.find(c=>c.slug===ch.slug)||ch;
    const b=ch.benchmark||{};
    const proj=ch.projected_revenue_usd||{};
    const daily=ch.projected_daily_revenue_usd||{};
    const monthly=ch.projected_monthly_revenue_usd||{};
    const actual=ch.actual_youtube_studio||{};
    const actualVal=v => (v===null||v===undefined)?'null':money(v);
    return '<div class="card rev-card"><div style="display:flex;justify-content:space-between;gap:8px;align-items:start"><div><h3>'+esc(ch.name)+'</h3><div class="handle">'+esc(ch.handle||'')+' · '+esc(ch.sector_name||'')+'</div></div><div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end"><span class="badge b-pre">'+esc(ch.monetization_status||'Pre-monetization')+'</span>'+postingBadge(live)+'</div></div>'
      +'<div class="meta" style="margin-top:8px"><b>Public views:</b> '+fmt(ch.shorts_views)+' Shorts · '+fmt(ch.long_form_views)+' long-form'+(ch.long_form_8plus_views?' · '+fmt(ch.long_form_8plus_views)+' on 8+ min videos':'')+'</div>'
      +'<div class="rev-rates">'
      +'<div><span>Per day (projected)</span><b>'+rangeUsdRate(daily)+'</b></div>'
      +'<div><span>30-Day Run-Rate</span><b>'+rangeUsdRate(monthly)+'</b></div>'
      +'<div><span>Lifetime Projected (Cumulative)</span><b>'+rangeUsd(proj.total)+'</b></div>'
      +'<div><span>Actual YouTube Studio</span><b>'+esc(actual.display||'null / Pre-monetization')+'</b></div>'
      +'</div>'
      +'<div class="rev-split">'
      +'<div class="rev-pane"><h4><span class="badge b-bench">Benchmark / projected</span></h4>'
      +'<div class="rev-metric"><span>Shorts RPM</span><b>'+rangeMoney(b.shorts_rpm_usd,2)+'</b></div>'
      +'<div class="rev-metric"><span>Shorts CPM</span><b>'+rangeMoney(b.shorts_cpm_usd,2)+'</b></div>'
      +'<div class="rev-metric"><span>Long-form RPM</span><b>'+rangeMoney(b.long_form_rpm_usd,2)+'</b></div>'
      +'<div class="rev-metric"><span>Long-form CPM</span><b>'+rangeMoney(b.long_form_cpm_usd,2)+'</b></div>'
      +'</div>'
      +'<div class="rev-pane actual"><h4><span class="badge b-actual">Actual YouTube Studio</span></h4>'
      +'<div class="rev-metric"><span>Revenue</span><b>'+actualVal(actual.revenue_usd)+'</b></div>'
      +'<div class="rev-metric"><span>Shorts RPM</span><b>'+actualVal(actual.shorts_rpm_usd)+'</b></div>'
      +'<div class="rev-metric"><span>Shorts CPM</span><b>'+actualVal(actual.shorts_cpm_usd)+'</b></div>'
      +'<div class="rev-metric"><span>Long-form RPM</span><b>'+actualVal(actual.long_form_rpm_usd)+'</b></div>'
      +'<div class="rev-metric"><span>Long-form CPM</span><b>'+actualVal(actual.long_form_cpm_usd)+'</b></div>'
      +'<div class="sub2">'+esc(actual.display||'null / Pre-monetization')+'</div></div></div>'
      +'<div class="rev-total"><div class="mon-row"><span>Per day (projected)</span><b>'+rangeUsdRate(daily)+'</b></div>'
      +'<div class="mon-meta"><span>Shorts '+rangeUsdRate(daily.shorts)+'</span><span>Long-form '+rangeUsdRate(daily.long_form)+'</span></div>'
      +'<div class="mon-row" style="margin-top:8px"><span>Lifetime cumulative (benchmark)</span><b>'+rangeUsd(proj.total)+'</b></div>'
      +'<div class="mon-meta"><span>Shorts '+rangeUsd(proj.shorts)+'</span><span>Long-form '+rangeUsd(proj.long_form)+'</span></div></div>'
      +(ch.url?'<div class="links"><a href="'+ch.url+'" target="_blank" rel="noopener">YouTube ↗</a></div>':'')
      +'</div>';
  }).join('');

  if(sectorNote) sectorNote.innerHTML='';
  sectorBody.innerHTML=(R.sectors||[]).map(s=>'<tr><td>'+esc(s.name)+'</td>'
    +'<td class="t">'+(s.studio_channels&&s.studio_channels.length?esc(s.studio_channels.join(', ')):'—')+'</td>'
    +'<td class="num">'+rangeMoney(s.shorts_rpm_usd,2)+'</td>'
    +'<td class="num">'+rangeMoney(s.shorts_cpm_usd,2)+'</td>'
    +'<td class="num">'+rangeMoney(s.long_form_rpm_usd,2)+'</td>'
    +'<td class="num">'+rangeMoney(s.long_form_cpm_usd,2)+'</td>'
    +'<td class="t">'+esc(s.air_niche||'')+'</td></tr>').join('') || '<tr><td colspan="7">No sector benchmarks loaded.</td></tr>';
}

function etToday(){
  return new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
}
function isLongFormVideo(v){
  if(!v) return false;
  if(typeof v.duration==='number' && v.duration>180) return true;
  if(v.type==='Video'||v.format==='Long-form'||v.format==='long') return true;
  if(v.type==='Short'||v.format==='short') return false;
  const url=String(v.url||'');
  if(url.includes('/shorts/')) return false;
  return false;
}
function dailyTarget(){
  const t=(D&&D.daily_posting_target)||DAILY_TARGET_FALLBACK;
  return {shorts:Number(t.shorts)||2, long_form:Number(t.long_form)||1};
}
function channelIsActive(c){
  return !!(c && c.active===true);
}
function postingBadge(c){
  const on=channelIsActive(c);
  return '<span class="badge '+(on?'b-active':'b-inactive')+'">'+(on?'Active':'Inactive')+'</span>';
}
function activeChannels(){
  return (D.channels||[]).filter(channelIsActive);
}
function activeSlugSet(){
  return new Set(activeChannels().map(c=>c.slug));
}
function videoIdFrom(item){
  if(!item) return null;
  if(item.id) return String(item.id);
  if(item.video_id) return String(item.video_id);
  const url=String(item.url||'');
  const m=url.match(/(?:shorts\/|watch\?v=|youtu\.be\/)([A-Za-z0-9_-]{6,})/);
  return m?m[1]:null;
}
function publicVideoIds(){
  return new Set((D.videos||[]).map(v=>v.id).filter(Boolean));
}
function liveUploadWins(item, slug, day){
  const id=videoIdFrom(item);
  if(id && publicVideoIds().has(id)) return true;
  const title=String(item.title||'').trim().toLowerCase();
  if(!title) return false;
  return (D.videos||[]).some(v=>v.channel_slug===slug && v.published===day && String(v.title||'').trim().toLowerCase()===title);
}
function missingToday(shorts, longForm, target){
  const sLeft=Math.max(0, target.shorts-shorts);
  const lLeft=Math.max(0, target.long_form-longForm);
  const parts=[];
  if(sLeft===1) parts.push('1 Short left');
  else if(sLeft>1) parts.push(sLeft+' Shorts left');
  if(lLeft) parts.push('long-form missing');
  return parts.join(' · ');
}
function scheduledToday(slug, day){
  const rows=[];
  const seen=new Set();
  const push=(item)=>{
    if(liveUploadWins(item, slug, day)) return;
    const key=(item.url||'')+'|'+(item.title||'')+'|'+(item.time||'');
    if(seen.has(key)) return;
    seen.add(key);
    rows.push(item);
  };
  for(const w of ((D.active_work||{}).items||[])){
    const c=w.calendar;
    if(!c||c.day!==day||c.channel!==slug) continue;
    if(!['scheduled','planned','held'].includes(c.status)) continue;
    const time=c.at?new Intl.DateTimeFormat('en-GB',{timeZone:'America/New_York',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(c.at)):'';
    push({id:videoIdFrom(w), title:w.title, url:w.url, time, kind:c.format==='long'?'Long-form':'Short', status:c.status});
  }
  for(const e of ((CAL&&CAL.entries)||[])){
    if(e.day!==day||e.channel!==slug) continue;
    if(!['scheduled','planned','held'].includes(e.status)) continue;
    const time=e.at?new Intl.DateTimeFormat('en-GB',{timeZone:'America/New_York',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(e.at)):'';
    push({id:videoIdFrom(e), title:e.title||e.title_public||'Scheduled upload', url:e.url, time, kind:e.format==='long'?'Long-form':'Short', status:e.status});
  }
  return rows.sort((a,b)=>String(a.time).localeCompare(String(b.time)));
}
function scheduledItems(slug, day){
  const rows=[];
  const seen=new Set();
  const add=(item)=>{
    if(liveUploadWins(item, slug, day)) return;
    const key=(item.title||'')+'|'+(item.kind||'');
    if(seen.has(key)) return;
    seen.add(key);
    rows.push(item);
  };
  for(const item of ((D.scheduled_uploads&&D.scheduled_uploads.items)||[])){
    if(item.channel_slug!==slug || item.day!==day) continue;
    add({id:item.id, title:item.title, url:item.url, time:item.published_time||'', kind:item.format==='long'?'Long-form':'Short', status:'scheduled'});
  }
  scheduledToday(slug, day).forEach(add);
  return rows;
}
function cellLinks(published, scheduled, kind){
  const bits=published.map(v=>{
    const title=esc(v.title||'Upload');
    const time=v.published_time?(' · '+esc(v.published_time)+' ET'):'';
    return v.url?'<div><a href="'+esc(v.url)+'" target="_blank" rel="noopener">'+title+'</a>'+time+'</div>':'<div>'+title+time+'</div>';
  });
  scheduled.filter(v=>v.kind===kind).forEach(v=>{
    const title=esc(v.title||'Scheduled');
    const time=v.time?(' scheduled '+esc(v.time.replace(/^0/,'').replace(/^(\d{1,2}):(\d{2})$/, (_,h,m)=>{const hr=Number(h); const ap=hr>=12?'PM':'AM'; const h12=((hr+11)%12)+1; return h12+':'+m+' '+ap;}))):' scheduled';
    bits.push(v.url?'<div class="sched"><a href="'+esc(v.url)+'" target="_blank" rel="noopener">'+title+'</a>'+time+'</div>':'<div class="sched">'+title+time+'</div>');
  });
  return bits.join('');
}
function todayStatus(shorts, longs, later, target){
  const schedShorts=later.filter(v=>v.kind!=='Long-form').length;
  const schedLongs=later.filter(v=>v.kind==='Long-form').length;
  if(shorts>=target.shorts && longs>=target.long_form) return {label:'Done', klass:'done'};
  if(shorts+schedShorts>=target.shorts && longs+schedLongs>=target.long_form && later.length){
    const next=later[0];
    return {label:'Done once '+(next.title||'the scheduled upload')+' airs', klass:'partial'};
  }
  if(!shorts && !longs && !later.length) return {label:'Nothing yet', klass:'nothing'};
  const missing=missingToday(shorts, longs, target) || 'Slots open';
  return {label:missing.charAt(0).toUpperCase()+missing.slice(1), klass:'partial'};
}
function renderToday(){
  const board=document.getElementById('todayBoard');
  const dayEl=document.getElementById('todayDay');
  if(!board) return;
  const day=etToday();
  const target=dailyTarget();
  if(dayEl) dayEl.textContent=day+' ET';
  const videos=(D.videos||[]).filter(v=>v.published===day);
  const active=D.channels.filter(channelIsActive);
  const inactive=D.channels.filter(c=>!channelIsActive(c));
  let done=0, shortsHave=0, longHave=0;
  const row=(c, track)=>{
    const ups=videos.filter(v=>v.channel_slug===c.slug);
    const shorts=ups.filter(v=>!isLongFormVideo(v));
    const longs=ups.filter(v=>isLongFormVideo(v));
    const later=track?scheduledItems(c.slug, day):[];
    const st=track?todayStatus(shorts.length, longs.length, later, target):{label:'Inactive', klass:'inactive'};
    if(track){
      shortsHave+=Math.min(shorts.length, target.shorts);
      longHave+=Math.min(longs.length, target.long_form);
      if(st.klass==='done') done+=1;
    }
    const href='channel.html?slug='+encodeURIComponent(c.slug);
    const note=c.status_note?'<div class="handle">'+esc(c.status_note)+'</div>':'';
    return '<tr class="today-'+st.klass+'"><td><a href="'+href+'"><b>'+esc(c.name)+'</b></a> '+postingBadge(c)+'<div class="handle">'+esc(c.handle||'')+'</div>'+note+'</td>'
      +'<td><b>'+shorts.length+(track?' of '+target.shorts:'')+'</b>'+cellLinks(shorts, later, 'Short')+'</td>'
      +'<td><b>'+longs.length+(track?' of '+target.long_form:'')+'</b>'+cellLinks(longs, later, 'Long-form')+'</td>'
      +'<td class="st-'+st.klass+'"><b>'+esc(st.label)+'</b></td></tr>';
  };
  const activeRows=active.map(c=>row(c,true)).join('');
  const shortsNeed=active.length*target.shorts;
  const longNeed=active.length*target.long_form;
  const pct=active.length?Math.round(100*done/active.length):0;
  board.innerHTML='<div class="today-sum"><div><b>'+done+' of '+active.length+'</b><span>active channels done · '+pct+'%</span></div>'
    +'<div><b>'+shortsHave+' of '+shortsNeed+'</b><span>Shorts on active channels</span></div>'
    +'<div><b>'+longHave+' of '+longNeed+'</b><span>Long-form on active channels</span></div></div>'
    +'<div class="tablewrap"><table class="today-table"><thead><tr><th>Channel</th><th>Shorts</th><th>Long-form</th><th>Status</th></tr></thead><tbody>'
    +activeRows
    +'</tbody></table></div>'
    +(inactive.length?'<details class="inactive-channels"><summary>Inactive channels ('+inactive.length+')</summary><div class="tablewrap"><table class="today-table"><thead><tr><th>Channel</th><th>Shorts</th><th>Long-form</th><th>Status</th></tr></thead><tbody>'
      +inactive.map(c=>row(c,false)).join('')
      +'</tbody></table></div></details>':'');
}
function applyChannelHash(){
  const m=String(location.hash||'').match(/^#channel\/([a-z0-9-]+)/);
  if(m){ location.replace('channel.html?slug='+encodeURIComponent(m[1])); return; }
  const page={
    '#today':'index.html','#monetization':'monetization.html','#revenue':'revenue.html',
    '#channels':'channels.html','#analytics':'charts.html','#videos':'videos.html',
    '#pipeline':'studio.html','#evals':'studio.html','#skills':'studio.html'
  }[location.hash];
  if(page && document.body.dataset.page==='today') location.replace(page);
}
window.addEventListener('hashchange', applyChannelHash);

function render(){
  renderToday();
  const k=D.kpis, q=D.approval_queue||[];
  const kpis=document.getElementById('kpis');
  if(kpis) kpis.innerHTML = [
    ['Active Channels', activeChannels().length, 'of '+D.channels.length+' tracked'],
    ['Combined Subscribers', fmt(k.combined_subscribers), 'YouTube channels'],
    ['Combined Views', fmt(k.combined_views), 'channel totals (About pages)'],
    ['Live Videos Tracked', k.live_videos, 'public uploads'],
    ['Approval Queue', q.length, q.map(x=>esc(x.title)+' · '+esc(x.file)).join('<br>')],
    ['Last Refreshed', '<span style="font-size:1rem">'+esc(D.refreshed)+'</span>', 'live snapshot'],
  ].map(([l,v,s])=>'<div class="kpi"><div class="l">'+l+'</div><div class="v">'+v+'</div><div class="s">'+s+'</div></div>').join('');

  const AW=D.active_work;
  if(AW && Array.isArray(AW.items) && document.getElementById('active-work-section')){
    document.getElementById('active-work-section').hidden=false;
    document.getElementById('activeWorkAsOf').textContent='as of '+AW.as_of;
    document.getElementById('activeWorkNote').textContent=AW.note||'';
    document.querySelector('#activeWorkTable tbody').innerHTML=AW.items.map(w=>
      '<tr><td class="t" style="white-space:normal;min-width:180px"><b>'+esc(w.title)+'</b></td><td style="white-space:normal">'+esc(w.channel)+'</td><td><span class="badge b-onboard">'+esc(w.status)+'</span></td><td style="white-space:normal;min-width:220px">'+esc(w.details)+(w.url&&/^https:\/\//.test(w.url)?' <a href="'+esc(w.url)+'" target="_blank" rel="noopener">YouTube ↗</a>':'')+'</td></tr>'
    ).join('');
  }

  if(document.getElementById('monChannels')) renderMonetization();
  if(document.getElementById('revChannels')) renderRevenue();
  renderChannelPage();

  const cards=document.getElementById('channelCards');
  if(cards) cards.innerHTML = D.channels.map(c=>{
    const mode = c.production_mode==='four_station_production_line' ? ['b-line','4-station line'] : (c.production_mode==='self_contained' ? ['b-solo','Self-contained'] : null);
    return '<div class="card'+(channelIsActive(c)?'':' card-inactive')+'"><div class="card-head"><div><h3>'+esc(c.name)+'</h3><div class="handle">'+esc(c.handle||c.platform)+'</div>'+(mode?'<span class="badge '+mode[0]+'">'+mode[1]+'</span>':'')+'</div>'+postingBadge(c)+'</div>'
      +(c.status_note?'<div class="meta">'+esc(c.status_note)+'</div>':'')
      +'<div class="stats"><div><b>'+fmt(c.subscribers)+'</b><span>Subscribers</span></div><div><b>'+fmt(c.total_views)+'</b><span>Total views</span></div><div><b>'+fmt(c.video_count)+'</b><span>Videos</span></div></div>'
      +(()=>{const latest=D.videos.filter(v=>v.channel_slug===c.slug).slice().sort((a,b)=>((b.published||'')+' '+(b.published_time||'')).localeCompare((a.published||'')+' '+(a.published_time||'')))[0];return latest?'<div class="meta"><b>Latest upload:</b> <a href="'+esc(latest.url)+'" target="_blank" rel="noopener">'+esc(latest.title)+'</a> · '+fmt(latest.views)+' views'+(latest.published?' · '+esc(latest.published):'')+'</div>':'';})()
      +'<div class="meta">'+esc(c.platform)+(c.joined?' · '+esc(c.joined):'')+'</div>'
      +'<div class="links"><a href="channel.html?slug='+encodeURIComponent(c.slug)+'">Open channel</a>'+(c.url?'<a href="'+c.url+'" target="_blank" rel="noopener">YouTube ↗</a>':'')+'</div></div>';
  }).join('');

  const sel=document.getElementById('chFilter');
  if(sel){
    [...new Set(D.videos.map(v=>v.channel))].forEach(c=>{const o=document.createElement('option');o.value=c;o.textContent=c;sel.appendChild(o);});
    ['q','chFilter'].forEach(id=>document.getElementById(id).addEventListener('input',renderVideos));
    document.getElementById('sortSel').addEventListener('change',e=>{[sortKey,sortDir]=e.target.value.split(':');renderVideos();});
    document.querySelectorAll('#vtable th[data-k]').forEach(th=>th.onclick=()=>{const k=th.dataset.k; if(sortKey===k) sortDir = sortDir==='asc'?'desc':'asc'; else {sortKey=k; sortDir = (k==='title'||k==='channel')?'asc':'desc';} renderVideos();});
    renderVideos();
  }

  const cls={'Gate':'gate','Publish':'pub'};
  const stages=(D.pipeline&&D.pipeline.length?D.pipeline:[
    {stage:'Station 1',name:'Script & Story',description:'Comics Lane Truth straight-canon full-issue walkthroughs and Shorts scripts. Multiverse What Ifs genuine-twist What-If scripts. Optional Comedy Studio punch-up pass.'},
    {stage:'Station 2',name:'Visuals & Animation',description:'Capture and render real comic-panel footage once for the flywheel: Comics Lane Truth canon first, then reused by Multiverse What Ifs and mirrored in Spanish by Multiverso with zero duplicate video generation. Character-accurate stills, native generation-time mouth movement, custom thumbnail.'},
    {stage:'Station 3',name:'Audio & Lip-Sync',description:'Voiceover, YouTube Audio Library music, mix, voice-driven eye glow for masked characters. No post-hoc lip sync. Mandatory audible-audio QA.'},
    {stage:'Station 4',name:'Assembly & QA',description:'Edit, captions, render, character and sync checks.'},
    {stage:'Gate',name:'Pre-Publish Approval',description:'Finished video, thumbnail and title go to Gabriel for review.'},
    {stage:'Publish',name:'Publish Public',description:'Only after approval, respecting the 8-hour gap and max 2/day rule.'},
  ]).map(s=>[s.stage,s.name,s.description,cls[s.stage]||'']);
  const pipe=document.getElementById('pipe');
  if(pipe) pipe.innerHTML = stages.map((s,i)=>'<div class="stage '+s[3]+'"><div class="n">'+s[0]+'</div><h4>'+s[1]+'</h4></div>'+(i<stages.length-1?'<div class="arrow">→</div>':'')).join('');
  const routines=document.getElementById('routines');
  if(routines) routines.innerHTML = D.routines.map(r=>'<div class="card"><h3 style="font-size:.95rem">'+esc(r.name)+'</h3><div class="meta"><b>When:</b> '+esc(r.when)+'</div><div class="meta">'+esc(r.rule)+'</div></div>').join('');
  if(document.getElementById('compGrid')) renderCompetition();
  if(document.getElementById('evalGrid')) renderEvals();

  const chips=document.getElementById('skillChips');
  if(chips){
    chips.innerHTML = '<span class="chip on" data-s="">All</span>'+Object.entries(STATIONS).map(([k,v])=>'<span class="chip" data-s="'+k+'">'+v+'</span>').join('');
    chips.querySelectorAll('.chip').forEach(ch=>ch.onclick=()=>{skillStation=ch.dataset.s;chips.querySelectorAll('.chip').forEach(x=>x.classList.toggle('on',x===ch));renderSkills();});
    renderSkills();
  }
  const foot=document.getElementById('foot');
  if(foot) foot.textContent = 'Snapshot: '+D.refreshed+'.';
}
function renderChannelPage(){
  const root=document.getElementById('channelPage');
  if(!root) return;
  const slug=new URLSearchParams(location.search).get('slug')||'';
  const c=D.channels.find(x=>x.slug===slug);
  const sw=document.getElementById('channelSwitch');
  if(sw){
    sw.innerHTML=D.channels.map(ch=>'<option value="'+esc(ch.slug)+'"'+(ch.slug===slug?' selected':'')+'>'+esc(ch.name)+'</option>').join('');
    sw.onchange=()=>{location.href='channel.html?slug='+encodeURIComponent(sw.value);};
  }
  if(!c){ root.innerHTML='<p>Channel not found. <a href="channels.html">Back to channels</a></p>'; return; }
  document.title=c.name+' · Content Studio Dashboard';
  const crumb=document.getElementById('crumb');
  if(crumb) crumb.innerHTML='<a href="index.html">Today</a> / <a href="channels.html">Channels</a> / '+esc(c.name);
  anSel=c.slug;
  const mon=(D.monetization&&D.monetization.channels||[]).find(x=>x.slug===c.slug);
  root.innerHTML='<div class="card'+(channelIsActive(c)?'':' card-inactive')+'"><div class="card-head"><div><h3>'+esc(c.name)+'</h3><div class="handle">'+esc(c.handle||'')+'</div></div>'+postingBadge(c)+'</div>'
    +(c.status_note?'<div class="meta">'+esc(c.status_note)+'</div>':'')
    +'<div class="stats"><div><b>'+fmt(c.subscribers)+'</b><span>Subscribers</span></div><div><b>'+fmt(c.total_views)+'</b><span>Views</span></div><div><b>'+fmt(c.video_count)+'</b><span>Videos</span></div></div>'
    +(c.url?'<div class="links"><a href="'+esc(c.url)+'" target="_blank" rel="noopener">YouTube ↗</a><a href="charts.html?slug='+encodeURIComponent(c.slug)+'">Charts</a><a href="monetization.html">Monetization</a></div>':'')
    +'</div>'
    +(mon?'<div class="mon-grid" id="monChannels"></div>':'');
  if(mon){
    const keep=D.monetization.channels;
    D.monetization.channels=[mon];
    renderMonetization();
    D.monetization.channels=keep;
  }
}

function renderCompetition(){
  const C=D.production_competition;
  const note=document.getElementById('compNote');
  const grid=document.getElementById('compGrid');
  if(!C){
    note.innerHTML='<b>Production eval:</b> waiting for the next dashboard snapshot.';
    grid.innerHTML='';
    return;
  }
  if(note) note.innerHTML='';
  const sides=[
    ['four_station_production_line','4-station production line','b-line'],
    ['self_contained_bots','Self-contained channel bot','b-solo'],
  ];
  grid.innerHTML=sides.map(([key,title,badge])=>{
    const side=C[key]||{};
    const slugs=side.channels||[];
    const chips=slugs.map(slug=>{
      const ch=D.channels.find(c=>c.slug===slug)||{name:slug};
      return '<span class="badge '+badge+'">'+esc(ch.name)+'</span>';
    }).join('');
    return '<div class="card comp-card"><div class="card-head"><h3>'+esc(title)+'</h3><span class="badge '+badge+'">'+slugs.length+' channel'+(slugs.length===1?'':'s')+'</span></div>'
      +'<div class="comp-chans">'+chips+'</div>'
      +'<div class="stats"><div><b>'+fmt(side.subscribers)+'</b><span>Subscribers</span></div><div><b>'+fmt(side.channel_views)+'</b><span>Channel views</span></div><div><b>'+fmt(side.public_uploads)+'</b><span>Public uploads</span></div></div>'
      +'<div class="meta"><b>Video views:</b> '+fmt(side.sum_video_views)+' · <b>Likes:</b> '+fmt(side.sum_likes)+' · <b>Uploads last 7 days:</b> '+fmt(side.uploads_last_7_days)+'</div></div>';
  }).join('');
}

function evalStatusBadge(status){
  if(status==='complete') return 'b-pass';
  if(status==='published'||status==='scoring') return 'b-eval-live';
  if(status==='planned') return 'b-hold';
  return 'b-eval-open';
}
function evalVerdictBadge(verdict){
  if(verdict==='adopt') return '<span class="badge b-adopt">adopt</span>';
  if(verdict==='iterate') return '<span class="badge b-iterate">iterate</span>';
  if(verdict==='drop') return '<span class="badge b-drop">drop</span>';
  return '<span class="badge b-hold">pending</span>';
}
function evalMetricCell(snapshot, key, studioOnly){
  if(!snapshot) return '—';
  const value=snapshot[key];
  if(value===null||value===undefined) return studioOnly?'—':'pending';
  if(key==='stayed_to_watch_pct'||key==='avg_pct_viewed') return pct(value,1);
  return fmt(value);
}
function evalLink(url, label){
  if(!url) return '<span class="muted">'+esc(label||'pending')+'</span>';
  return '<a href="'+esc(url)+'" target="_blank" rel="noopener">'+esc(label||url)+' ↗</a>';
}
function renderEvals(){
  const note=document.getElementById('evalNote');
  const summary=document.getElementById('evalSummary');
  const chips=document.getElementById('evalChips');
  const grid=document.getElementById('evalGrid');
  if(!note||!summary||!chips||!grid) return;
  if(!E || !Array.isArray(E.tests) || !E.tests.length){
    note.innerHTML='<b>Tests &amp; Evals:</b> waiting for the static eval registry.';
    summary.innerHTML=''; chips.innerHTML=''; grid.innerHTML='';
    return;
  }
  if(note) note.innerHTML='';
  const tests=E.tests;
  const open=tests.filter(t=>t.status!=='complete').length;
  const done=tests.filter(t=>t.status==='complete').length;
  const pendingVerdict=tests.filter(t=>!t.verdict).length;
  summary.innerHTML=[
    ['Open tests', fmt(open), 'planned, in progress, published, or scoring'],
    ['Completed tests', fmt(done), 'verdict recorded'],
    ['Pending verdicts', fmt(pendingVerdict), 'adopt, iterate, or drop'],
    ['Registry updated', '<span style="font-size:1rem">'+esc(E.updated_at_et||'—')+'</span>', 'static evals.json'],
  ].map(([l,v,s])=>'<div class="kpi"><div class="l">'+l+'</div><div class="v">'+v+'</div><div class="s">'+s+'</div></div>').join('');
  const filters=[['all','All'],['open','Open'],['complete','Completed']];
  chips.innerHTML=filters.map(([k,n])=>'<span class="chip'+(evalFilter===k?' on':'')+'" data-f="'+k+'">'+n+'</span>').join('');
  chips.querySelectorAll('.chip').forEach(ch=>ch.onclick=()=>{evalFilter=ch.dataset.f;renderEvals();});
  const rows=tests.filter(t=>evalFilter==='all'||(evalFilter==='complete'?t.status==='complete':t.status!=='complete'));
  grid.innerHTML=rows.map(t=>{
    const vars=(t.variables_tested||[]).map(v=>'<li>'+esc(v)+'</li>').join('');
    const held=(t.held_constant||[]).map(v=>'<li>'+esc(v)+'</li>').join('');
    const baseline=(t.baseline&&t.baseline.videos||[]).map(v=>'<div class="meta"><b>'+esc(v.label||'Baseline')+':</b> '+esc(v.title||'')+' · '+evalLink(v.url,'Watch')+'</div>').join('');
    const ref=t.reference||{};
    const testVideo=t.test_video||{};
    const windows=['24h','72h','7d'];
    const metricRows=windows.map(window=>{
      const pair=(t.metrics||{})[window]||{};
      const testSnap=pair.test||{};
      const baseSnap=pair.baseline||{};
      return '<tr><td>'+window+'</td>'
        +'<td class="num">'+evalMetricCell(testSnap,'views')+'</td>'
        +'<td class="num">'+evalMetricCell(baseSnap,'views')+'</td>'
        +'<td class="num">'+evalMetricCell(testSnap,'stayed_to_watch_pct',true)+'</td>'
        +'<td class="num">'+evalMetricCell(testSnap,'avg_pct_viewed',true)+'</td>'
        +'<td class="num">'+evalMetricCell(testSnap,'likes')+'</td>'
        +'<td class="num">'+evalMetricCell(testSnap,'subs_gained',true)+'</td></tr>';
    }).join('');
    return '<div class="card eval-card"><div class="card-head"><div><h3>'+esc(t.id)+' · '+esc(t.title)+'</h3>'
      +'<div class="handle">'+esc(t.channel||'')+' · '+esc(t.handle||'')+' · '+esc(t.format||'')+'</div></div>'
      +'<div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end"><span class="badge '+evalStatusBadge(t.status)+'">'+esc(t.status||'')+'</span>'+evalVerdictBadge(t.verdict)+'</div></div>'
      +(t.status_note?'<div class="meta">'+esc(t.status_note)+'</div>':'')
      +'<p class="eval-hyp"><b>Hypothesis:</b> '+esc(t.hypothesis||'')+'</p>'
      +'<div class="eval-split"><div class="eval-pane"><h4>Variables tested</h4><ul>'+vars+'</ul></div>'
      +'<div class="eval-pane"><h4>Held constant vs baseline</h4><ul>'+held+'</ul>'
      +'<div class="meta" style="margin-top:8px"><b>Baseline:</b> '+esc((t.baseline&&t.baseline.label)||'')+'</div>'+baseline+'</div></div>'
      +'<div class="links"><span>Reference: '+evalLink(ref.url, (ref.channel?ref.channel+' · ':'')+(ref.title||'Reference'))+'</span>'
      +'<span>Test: '+evalLink(testVideo.url, testVideo.title||'pending review')+'</span></div>'
      +(ref.snapshot_note?'<div class="sub2">'+esc(ref.snapshot_note)+'</div>':'')
      +'<div class="tablewrap eval-metrics"><table><thead><tr><th>Window</th><th class="num">Test views</th><th class="num">Baseline views</th><th class="num">Stayed-to-watch %</th><th class="num">Avg % viewed</th><th class="num">Likes</th><th class="num">Subs gained</th></tr></thead><tbody>'
      +metricRows+'</tbody></table></div>'
      +'<div class="meta" style="margin-top:8px"><b>Verdict:</b> '+(t.verdict?esc(t.verdict):'pending')+(t.verdict_note?' · '+esc(t.verdict_note):'')+'</div></div>';
  }).join('') || '<div class="empty">No tests match this filter.</div>';
}

function renderVideos(){
  const q=document.getElementById('q').value.trim().toLowerCase(), ch=document.getElementById('chFilter').value;
  let rows=D.videos.filter(v=>(!ch||v.channel===ch)&&(!q||v.title.toLowerCase().includes(q)));
  rows.sort((a,b)=>{let x=a[sortKey],y=b[sortKey];
    if(sortKey==='published'){x=(a.published||'')+(a.published_time||'');y=(b.published||'')+(b.published_time||'');}
    if(x===null||x===undefined) return 1; if(y===null||y===undefined) return -1;
    const r = (typeof x==='number')? x-y : String(x).localeCompare(String(y));
    return sortDir==='asc'? r : -r;});
  document.querySelector('#vtable tbody').innerHTML = rows.map(v=>'<tr><td class="t">'+esc(v.title)+(v.type==='Video'?' <span class="badge b-hold">Video</span>':'')+'</td><td>'+esc(v.channel)+'</td><td>'+esc(v.published)+' '+esc(v.published_time||'')+'</td><td class="num">'+fmt(v.views)+'</td><td class="num">'+fmt(v.likes)+'</td><td class="num">'+fmt(v.comments)+'</td><td><a href="'+v.url+'" target="_blank" rel="noopener">Watch ↗</a></td></tr>').join('') || '<tr><td colspan="7">No videos match.</td></tr>';
  document.getElementById('videoCount').textContent = rows.length+' of '+D.videos.length+' live videos';
}

function ab(label,val){ if(!val) return ''; const c=val==='Pass'?'b-pass':(val==='Warn'?'b-warn':'b-fail'); return '<span class="badge '+c+'" style="margin-right:4px">'+label+': '+val+'</span>'; }
function renderSkills(){
  const rows=D.skills.filter(s=>!skillStation||s.station===skillStation);
  document.querySelector('#stable tbody').innerHTML = rows.map(s=>{
    const a=s.audits||{}; const audits = s.kind==='studio' ? '<span class="badge b-hold">Studio-built</span>' : (ab('Trust Hub',a['Gen Agent Trust Hub'])+ab('Socket',a['Socket'])+ab('Snyk',a['Snyk']));
    return '<tr><td>'+esc(s.name)+'</td><td>'+esc(s.source)+'</td><td>'+esc(STATIONS[s.station]||s.station)+'</td><td class="num">'+esc(s.installs||'—')+'</td><td>'+audits+'</td><td><a href="'+s.url+'" target="_blank" rel="noopener">Open ↗</a></td></tr>';}).join('');
  document.getElementById('skillCount').textContent = rows.length+' skills';
}

function drawCharts(){
  if(!D || typeof Chart==='undefined') return;
  charts.forEach(c=>c.destroy()); charts=[];
  const cs=getComputedStyle(document.documentElement), text=cs.getPropertyValue('--muted').trim(), line=cs.getPropertyValue('--line').trim();
  const chans=D.channels.filter(c=>c.id && channelIsActive(c));
  const mk=(id,key)=>{const el=document.getElementById(id); if(!el) return; charts.push(new Chart(el,{type:'bar',data:{labels:chans.map(c=>c.name),datasets:[{data:chans.map(c=>c[key]),backgroundColor:chans.map((_,i)=>COLORS[i%COLORS.length]),borderRadius:6}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:text},grid:{color:line}},y:{ticks:{color:text},grid:{display:false}}}}}));};
  mk('cSubs','subscribers'); mk('cViews','total_views'); mk('cVids','video_count');
  drawStudioTrends(text, line);
}
function historySeries(slug, key){
  const snaps=(H&&H.snapshots)||[];
  return snaps.map(s=>({x:s.date, y: slug==='all' ? (key==='views'?s.combined_views:s.combined_subscribers) : (((s.channels||{})[slug]||{})[key==='views'?'views':'subscribers'])}));
}
function lineChart(id, datasets, text, line){
  const el=document.getElementById(id); if(!el || typeof Chart==='undefined') return null;
  const chart=new Chart(el,{type:'line',data:{datasets},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{labels:{color:text,boxWidth:12,font:{size:11}}}},scales:{x:{ticks:{color:text,maxTicksLimit:8},grid:{color:line}},y:{beginAtZero:true,ticks:{color:text},grid:{color:line}}}}});
  return chart;
}
function drawStudioTrends(text, line){
  const snaps=(H&&H.snapshots)||[];
  if(!snaps.length) return;
  const labels=snaps.map(s=>s.date.slice(5));
  const mkLine=(id, key, color)=>{
    const el=document.getElementById(id); if(!el) return;
    charts.push(new Chart(el,{type:'line',data:{labels, datasets:[{label:key, data:snaps.map(s=>key==='views'?s.combined_views:s.combined_subscribers), borderColor:color, backgroundColor:color+'33', tension:.25, fill:true, pointRadius:3}]}, options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:text},grid:{color:line}},y:{beginAtZero:false,ticks:{color:text},grid:{color:line}}}}}));
  };
  mkLine('tViews','views','#22d3ee');
  mkLine('tSubs','subscribers','#7c5cff');
  const splitEl=document.getElementById('tSplit');
  if(splitEl){
    let shorts=0, longForm=0, shortViews=0, longViews=0;
    const activeSlugs=activeSlugSet();
    (D.videos||[]).forEach(v=>{ if(!activeSlugs.has(v.channel_slug)) return; if(isLongFormVideo(v)){ longForm++; longViews+=v.views||0;} else { shorts++; shortViews+=v.views||0;} });
    charts.push(new Chart(splitEl,{type:'doughnut',data:{labels:['Shorts','Long-form'],datasets:[{data:[shorts,longForm],backgroundColor:['#7c5cff','#22d3ee'],borderWidth:0}]},options:{responsive:true,maintainAspectRatio:false,cutout:'62%',plugins:{legend:{position:'bottom',labels:{color:text}}}}}));
    const stats=document.getElementById('tSplitStats');
    if(stats) stats.innerHTML='<div><b>'+fmt(shorts)+'</b><span>Shorts · '+fmt(shortViews)+' views</span></div><div><b>'+fmt(longForm)+'</b><span>Long-form · '+fmt(longViews)+' views</span></div>';
  }
  const cad=document.getElementById('tCadence');
  if(cad){
    const activeSlugs=activeSlugSet();
    const activeVideos=(D.videos||[]).filter(v=>activeSlugs.has(v.channel_slug));
    const days=[...new Set(activeVideos.map(v=>v.published).filter(Boolean))].sort().slice(-21);
    charts.push(new Chart(cad,{type:'bar',data:{labels:days.map(d=>d.slice(5)),datasets:[{label:'Uploads', data:days.map(d=>activeVideos.filter(v=>v.published===d).length), backgroundColor:'#7c5cff', borderRadius:4}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:text},grid:{display:false}},y:{beginAtZero:true,ticks:{color:text,precision:0},grid:{color:line}}}}}));
  }
  const top=document.getElementById('tTop');
  if(top){
    const activeSlugs=activeSlugSet();
    const rows=[...(D.videos||[])].filter(v=>activeSlugs.has(v.channel_slug)).sort((a,b)=>(b.views||0)-(a.views||0)).slice(0,8);
    charts.push(new Chart(top,{type:'bar',data:{labels:rows.map(v=>shortTitle(v.title,22)),datasets:[{data:rows.map(v=>v.views||0), backgroundColor:'#22d3ee', borderRadius:4}]},options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:text},grid:{color:line}},y:{ticks:{color:text,font:{size:10}},grid:{display:false}}}}}));
  }
}
/* ===== Per-channel deep-dive analytics ===== */
let anSel='all', anCharts=[];
const AN = () => D.analytics || null;
const chName = slug => (D.channels.find(c=>c.slug===slug)||{}).name || slug;
const chColor = slug => COLORS[Math.max(0,D.channels.findIndex(c=>c.slug===slug))%COLORS.length];
const pct = (n,d=1) => (n===null||n===undefined)?'—':Number(n).toFixed(d)+'%';
const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const etParts = iso => { const m=String(iso).match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/); return m?{y:+m[1],mo:+m[2],d:+m[3],h:m[4]||'00',mi:m[5]||'00'}:null; };
const etLabel = iso => { const p=etParts(iso); return p?MON[p.mo-1]+' '+p.d:''; };
const etFull = iso => { const p=etParts(iso); return p?MON[p.mo-1]+' '+p.d+', '+p.y+' '+p.h+':'+p.mi+' ET':''; };
const shortTitle = (t,n=34) => { t=String(t||'').replace(/\s*#shorts\s*/ig,' ').trim(); return t.length>n?t.slice(0,n-1)+'…':t; };
const SHORT_CH={'multiverse-what-ifs':'MWI','crossover-clash':'CC','multiverso-que-pasaria-si':'MQPS','nuvo-cuts':'Nuvo','history-after-dark':'HAD','stillwater-after-dark':'SWAD','comics-lane-truth':'CLT'};
const shortChan=slug=>SHORT_CH[slug]||chName(slug);
const wrapLabel=(t,n=24)=>{t=String(t||''); if(t.length<=n) return t; const cut=t.lastIndexOf(' ',n); const a=cut>8?t.slice(0,cut):t.slice(0,n); let b=t.slice(a.length).trim(); if(b.length>n) b=b.slice(0,n-1)+'…'; return [a,b];};
const ts = iso => new Date(iso).getTime();

function themeCols(){const cs=getComputedStyle(document.documentElement);return {text:cs.getPropertyValue('--muted').trim(),line:cs.getPropertyValue('--line').trim(),fg:cs.getPropertyValue('--text').trim(),panel:cs.getPropertyValue('--panel').trim()};}

function setupAnalytics(){
  const A=AN(); const chartsBox=document.getElementById('anCharts');
  if(!chartsBox) return;
  if(!A){ chartsBox.hidden=true; return; }
  const slug=new URLSearchParams(location.search).get('slug');
  if(slug) anSel=slug;
  const tabs=document.getElementById('anTabs');
  if(tabs){
    const items=[['all','Active channels']].concat(D.channels.map(c=>[c.slug,c.name+(channelIsActive(c)?'':' · Inactive')]));
    tabs.innerHTML=items.map(([k,n])=>'<span class="chip'+(k===anSel?' on':'')+'" role="tab" tabindex="0" aria-selected="'+(k===anSel)+'" data-ch="'+esc(k)+'">'+esc(n)+'</span>').join('');
    const pick=el=>{anSel=el.dataset.ch; tabs.querySelectorAll('.chip').forEach(x=>{const on=x===el;x.classList.toggle('on',on);x.setAttribute('aria-selected',on);}); renderAnalytics();};
    tabs.querySelectorAll('.chip').forEach(ch=>{ch.onclick=()=>pick(ch); ch.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(ch);}};});
  }
  const pulled=document.getElementById('anPulled');
  if(pulled) pulled.textContent=etFull(A.pulled_at_et);
  renderAnalytics();
}

function chanUploads(slug){
  const active=activeSlugSet();
  return AN().uploads.filter(u=>u.published_at_et&&(slug==='all'?active.has(u.channel_slug):u.channel_slug===slug)).sort((a,b)=>a.published_at_et.localeCompare(b.published_at_et));
}
function summaryFromUploads(ups, fallback){
  const base=fallback||{};
  if(!ups.length) return base;
  const shorts=ups.filter(u=>u.format!=='Long-form');
  const longs=ups.filter(u=>u.format==='Long-form');
  const sumViews=ups.reduce((a,u)=>a+(u.views||0),0);
  const knownLikes=ups.filter(u=>u.likes!==null&&u.likes!==undefined);
  const sumLikes=knownLikes.reduce((a,u)=>a+(u.likes||0),0);
  const likeViews=knownLikes.reduce((a,u)=>a+(u.views||0),0);
  const latest=ups[ups.length-1];
  return Object.assign({}, base, {
    uploads: ups.length,
    shorts: shorts.length,
    long_form: longs.length,
    shorts_views: shorts.reduce((a,u)=>a+(u.views||0),0),
    long_form_views: longs.reduce((a,u)=>a+(u.views||0),0),
    sum_views: sumViews,
    avg_views_per_upload: Math.round(sumViews/ups.length),
    median_views: ups.map(u=>u.views||0).sort((a,b)=>a-b)[Math.floor(ups.length/2)],
    sum_likes_known: sumLikes,
    like_rate_pct: likeViews? (100*sumLikes/likeViews) : base.like_rate_pct,
    latest_upload_et: latest.published_at_et,
  });
}

function renderAnalytics(){
  const A=AN(); if(!A || typeof Chart==='undefined' || !document.getElementById('anCharts')) return;
  anCharts.forEach(c=>c.destroy()); anCharts=[];
  const ups = chanUploads(anSel);
  const info = anSel==='all' ? {has_data:ups.length>0, summary:summaryFromUploads(ups, A.all.summary)} : (A.channels[anSel]||{has_data:false});
  const empty=document.getElementById('anEmpty'), chartsBox=document.getElementById('anCharts');
  const basis=document.getElementById('anBasis');
  if(basis) basis.innerHTML='';
  if(!info.has_data || !ups.length){
    const c=D.channels.find(x=>x.slug===anSel)||{};
    empty.hidden=false; chartsBox.hidden=true; document.getElementById('anKpis').innerHTML='';
    empty.innerHTML='<b style="color:var(--text)">'+esc(c.name||anSel)+'</b><br>No public YouTube upload data for this channel'+(c.note?' — '+esc(c.note):'.');
    return;
  }
  if(empty) empty.hidden=true; chartsBox.hidden=false;
  drawChannelHistory(anSel);
  const s=info.summary, T=themeCols();
  const scope = anSel==='all'?('all '+activeChannels().filter(c=>c.id).length+' active YouTube channels'):chName(anSel);
  const rv=s.recent_vs_earlier_pct;
  document.getElementById('anKpis').innerHTML=[
    ['Uploads', fmt(s.uploads), s.shorts+' Shorts · '+s.long_form+' long-form'],
    ['Lifetime Views (sum of uploads)', fmt(s.sum_views), scope],
    ['Avg Views / Upload', fmt(s.avg_views_per_upload), 'median '+fmt(s.median_views)],
    ['Like Rate', pct(s.like_rate_pct,2), fmt(s.sum_likes_known)+' likes'],
    ['Uploads / Week', s.uploads_per_week===null||s.uploads_per_week===undefined?'—':Number(s.uploads_per_week).toFixed(1), 'median gap '+(s.median_gap_hours===null||s.median_gap_hours===undefined?'—':Number(s.median_gap_hours).toFixed(1)+' h')],
    ['Latest Upload', '<span style="font-size:1rem">'+esc(etFull(s.latest_upload_et))+'</span>', (s.days_since_latest_upload===null||s.days_since_latest_upload===undefined)?'':Number(s.days_since_latest_upload).toFixed(1)+' days before pull'],
    ['Recent vs Earlier Uploads', anSel==='all'?'<span style="font-size:1rem">Per channel</span>':(rv===null||rv===undefined?'—':'<span class="'+(rv>=0?'up':'down')+'">'+(rv>0?'+':'')+Number(rv).toFixed(1)+'%</span>'), anSel==='all'?'pick a channel tab to compare':(s.recent_half?('avg '+fmt(s.recent_half.avg_views)+' vs '+fmt(s.earlier_half.avg_views)+' views, by publish order'):'needs 4+ uploads')],
    ['Avg Duration', s.avg_duration_s?Number(s.avg_duration_s).toFixed(0)+' s':'—', 'per upload'],
  ].map(([l,v,sb])=>'<div class="kpi"><div class="l">'+l+'</div><div class="v">'+v+'</div><div class="s">'+sb+'</div></div>').join('');

  const allT = ups.map(u=>ts(u.published_at_et));
  const xmin=Math.min(...allT)-12*3600e3, xmax=Math.max(...allT)+12*3600e3;
  const xScale = {type:'linear',min:xmin,max:xmax,ticks:{color:T.text,maxTicksLimit:8,callback:v=>etLabel(new Date(v).toLocaleString('sv-SE',{timeZone:'America/New_York'}).replace(' ','T'))},grid:{color:T.line},title:{display:true,text:'Publish date (ET)',color:T.text}};
  const tipTitle = items => { const r=items[0]&&items[0].raw; return r&&r.u? etFull(r.u.published_at_et) : ''; };
  const legend={labels:{color:T.text,boxWidth:12,font:{size:11}}};

  // 1) Views trend
  const trendDs=[];
  const slugs = anSel==='all' ? D.channels.filter(c=>channelIsActive(c)&&A.channels[c.slug]&&A.channels[c.slug].has_data).map(c=>c.slug) : [anSel];
  slugs.forEach(slug=>{
    const cu=chanUploads(slug), col=chColor(slug), w=A.moving_average_window||3;
    trendDs.push({label:chName(slug)+' · upload views',data:cu.map(u=>({x:ts(u.published_at_et),y:u.views,u})),borderColor:col,backgroundColor:col,showLine:anSel!=='all',borderWidth:1.5,pointRadius:anSel==='all'?4:5,pointStyle:cu.map(u=>u.format==='Long-form'?'rectRot':'circle'),tension:.25,order:2});
    const ma=cu.map((u,i)=>{ if(i<w-1) return null; const win=cu.slice(i-w+1,i+1); return {x:ts(u.published_at_et),y:win.reduce((a,b)=>a+(b.views||0),0)/win.length,u};}).filter(Boolean);
    if(ma.length) trendDs.push({label:chName(slug)+' · '+w+'-upload moving avg',data:ma,borderColor:anSel==='all'?col:'#f59e0b',backgroundColor:'transparent',borderDash:[6,4],borderWidth:2.5,pointRadius:0,tension:.3,order:1,ma:true});
  });
  anCharts.push(new Chart(document.getElementById('anTrend'),{type:'line',data:{datasets:trendDs},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'nearest',intersect:false},plugins:{legend:{labels:{color:T.text,boxWidth:12,font:{size:11},filter:it=>!trendDs[it.datasetIndex].ma}},tooltip:{callbacks:{title:tipTitle,label:c=>{const r=c.raw; if(!r.u) return c.dataset.label+': '+fmt(Math.round(r.y)); return c.dataset.label.includes('moving')? c.dataset.label+': '+fmt(Math.round(r.y)) : shortTitle(r.u.title,60)+' — '+fmt(r.y)+' views · '+fmt(r.u.likes)+' likes'+(r.u.format==='Long-form'?' · long-form':'');}}}},scales:{x:xScale,y:{beginAtZero:true,ticks:{color:T.text},grid:{color:T.line},title:{display:true,text:'Lifetime views per upload',color:T.text}}}}}));

  // 2) Cumulative growth (per channel, step lines)
  const cumDs=slugs.map(slug=>{
    const cu=chanUploads(slug); let run=0; const col=chColor(slug);
    const pts=cu.map(u=>{run+=u.views||0; return {x:ts(u.published_at_et),y:run,u};});
    if(pts.length) pts.push({x:Math.max(ts(A.pulled_at_et),pts[pts.length-1].x),y:run,pull:true});
    return {label:chName(slug),data:pts,borderColor:col,backgroundColor:col+'33',stepped:true,borderWidth:2.2,pointRadius:pts.map(p=>p.pull?0:3),fill:anSel!=='all'};
  });
  if(anSel==='all'){
    let run=0; const pts=ups.map(u=>{run+=u.views||0; return {x:ts(u.published_at_et),y:run,u};});
    pts.push({x:Math.max(ts(A.pulled_at_et),pts[pts.length-1].x),y:run,pull:true});
    cumDs.push({label:'All channels combined',data:pts,borderColor:T.fg,borderDash:[4,4],stepped:true,borderWidth:2,pointRadius:0,fill:false});
  }
  anCharts.push(new Chart(document.getElementById('anCum'),{type:'line',data:{datasets:cumDs},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'nearest',intersect:false},plugins:{legend,tooltip:{callbacks:{title:tipTitle,label:c=>c.dataset.label+': '+fmt(c.raw.y)+(c.raw.u?' (after "'+shortTitle(c.raw.u.title,40)+'")':' (at data pull)')}}},scales:{x:xScale,y:{beginAtZero:true,ticks:{color:T.text},grid:{color:T.line},title:{display:true,text:'Cumulative lifetime views',color:T.text}}}}}));

  // 3) Like rate per upload
  const lr=ups.map(u=>({u,v:(u.views&&u.likes!==null&&u.likes!==undefined)?100*u.likes/u.views:null}));
  anCharts.push(new Chart(document.getElementById('anLike'),{type:'bar',data:{labels:lr.map(r=>etLabel(r.u.published_at_et)),datasets:[
      {type:'bar',label:'Like rate %',data:lr.map(r=>r.v),backgroundColor:lr.map(r=>chColor(r.u.channel_slug)+'cc'),borderRadius:4,order:2},
      {type:'line',label:'Channel like rate '+pct(s.like_rate_pct,2),data:lr.map(()=>s.like_rate_pct),borderColor:'#f59e0b',borderDash:[6,4],borderWidth:2,pointRadius:0,order:1}
    ]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend,tooltip:{callbacks:{title:items=>{const r=lr[items[0].dataIndex];return r?shortTitle(r.u.title,60):'';},afterTitle:items=>{const r=lr[items[0].dataIndex];return r?chName(r.u.channel_slug)+' · '+etFull(r.u.published_at_et):'';},label:c=>c.dataset.type==='line'?c.dataset.label:('Like rate: '+pct(c.raw,2)+' ('+fmt(lr[c.dataIndex].u.likes)+' / '+fmt(lr[c.dataIndex].u.views)+')')}}},scales:{x:{ticks:{color:T.text,maxRotation:60,autoSkip:true},grid:{display:false},title:{display:true,text:'Uploads in publish order',color:T.text}},y:{beginAtZero:true,ticks:{color:T.text,callback:v=>v+'%'},grid:{color:T.line}}}}}));

  // 4) Average views per upload
  const avgTitle=document.getElementById('anAvgTitle');
  if(anSel==='all'){
    avgTitle.innerHTML='Average Views per Upload <span class="sub">by channel</span>';
    const rows=slugs.map(slug=>({slug,s:A.channels[slug].summary}));
    anCharts.push(new Chart(document.getElementById('anAvg'),{type:'bar',data:{labels:rows.map(r=>wrapLabel(chName(r.slug),20)),datasets:[
      {label:'Average views',data:rows.map(r=>r.s.avg_views_per_upload),backgroundColor:rows.map(r=>chColor(r.slug)),borderRadius:5},
      {label:'Median views',data:rows.map(r=>r.s.median_views),backgroundColor:rows.map(r=>chColor(r.slug)+'55'),borderColor:rows.map(r=>chColor(r.slug)),borderWidth:1,borderRadius:5}]},
      options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend},scales:{x:{beginAtZero:true,ticks:{color:T.text},grid:{color:T.line}},y:{ticks:{color:T.text},grid:{display:false}}}}}));
  } else {
    avgTitle.innerHTML='Views per Upload vs Channel Average <span class="sub">lifetime views</span>';
    anCharts.push(new Chart(document.getElementById('anAvg'),{type:'bar',data:{labels:ups.map(u=>etLabel(u.published_at_et)),datasets:[
      {type:'bar',label:'Views',data:ups.map(u=>u.views),backgroundColor:ups.map(u=>(u.views||0)>=(s.avg_views_per_upload||0)?chColor(anSel):chColor(anSel)+'66'),borderRadius:4,order:2},
      {type:'line',label:'Average '+fmt(s.avg_views_per_upload),data:ups.map(()=>s.avg_views_per_upload),borderColor:'#f59e0b',borderDash:[6,4],borderWidth:2,pointRadius:0,order:1}]},
      options:{responsive:true,maintainAspectRatio:false,plugins:{legend,tooltip:{callbacks:{title:items=>shortTitle(ups[items[0].dataIndex].title,60)}}},scales:{x:{ticks:{color:T.text,maxRotation:60},grid:{display:false}},y:{beginAtZero:true,ticks:{color:T.text},grid:{color:T.line}}}}}));
  }

  // 5) Top vs bottom performers
  const n = anSel==='all'?5:Math.min(3,Math.ceil(ups.length/2));
  const byViews=[...ups].sort((a,b)=>(b.views||0)-(a.views||0));
  const top=byViews.slice(0,n), bot=byViews.slice(-n).reverse().filter(u=>!top.includes(u));
  const tb=top.map(u=>({u,k:'Top'})).concat(bot.map(u=>({u,k:'Bottom'})));
  anCharts.push(new Chart(document.getElementById('anTopBottom'),{type:'bar',data:{labels:tb.map(r=>(r.k==='Top'?'▲ ':'▼ ')+(anSel==='all'?shortChan(r.u.channel_slug)+': ':'')+shortTitle(r.u.title,anSel==='all'?20:24)),datasets:[{label:'Lifetime views',data:tb.map(r=>r.u.views),backgroundColor:tb.map(r=>r.k==='Top'?'#22c55ecc':'#ef4444aa'),borderRadius:4}]},
    options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},tooltip:{callbacks:{title:items=>tb[items[0].dataIndex].k+' performer: '+tb[items[0].dataIndex].u.title,label:c=>{const u=tb[c.dataIndex].u;return fmt(u.views)+' views · '+fmt(u.likes)+' likes · '+chName(u.channel_slug)+' · '+etLabel(u.published_at_et);}}}},scales:{x:{beginAtZero:true,ticks:{color:T.text},grid:{color:T.line}},y:{ticks:{color:T.text,font:{size:10},autoSkip:false},grid:{display:false}}}}}));

  // 6) Shorts vs long-form
  const split=[['Shorts',s.shorts,s.shorts_views,'#7c5cff'],['Long-form',s.long_form,s.long_form_views,'#22d3ee']];
  anCharts.push(new Chart(document.getElementById('anSplit'),{type:'doughnut',data:{labels:split.map(r=>r[0]),datasets:[{data:split.map(r=>r[1]),backgroundColor:split.map(r=>r[3]),borderColor:T.panel,borderWidth:2}]},
    options:{responsive:true,maintainAspectRatio:false,cutout:'62%',plugins:{legend:{position:'bottom',labels:{color:T.text,boxWidth:12,font:{size:11}}},tooltip:{callbacks:{label:c=>c.label+': '+c.raw+' uploads'}}}}}));
  document.getElementById('anSplitStats').innerHTML=split.map(r=>'<div><b>'+fmt(r[1])+'</b><span>'+r[0]+' · '+fmt(r[2])+' views'+(r[1]?' · avg '+fmt(Math.round(r[2]/r[1])):'')+'</span></div>').join('');

  // 7) Posting cadence
  const days=[]; { const p0=etParts(ups[0].published_at_et), p1=etParts(ups[ups.length-1].published_at_et); let d=new Date(Date.UTC(p0.y,p0.mo-1,p0.d)); const end=Date.UTC(p1.y,p1.mo-1,p1.d); while(d.getTime()<=end){ days.push(d.toISOString().slice(0,10)); d=new Date(d.getTime()+86400e3);} }
  const cadDs=slugs.map(slug=>({label:chName(slug),data:days.map(dy=>ups.filter(u=>u.channel_slug===slug&&u.published_at_et.slice(0,10)===dy).length),backgroundColor:chColor(slug),borderRadius:3,stack:'u'}));
  anCharts.push(new Chart(document.getElementById('anCadence'),{type:'bar',data:{labels:days.map(etLabel),datasets:cadDs},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:anSel==='all',labels:{color:T.text,boxWidth:12,font:{size:11}}}},scales:{x:{stacked:true,ticks:{color:T.text,maxRotation:60,autoSkip:true,maxTicksLimit:14},grid:{display:false}},y:{stacked:true,beginAtZero:true,ticks:{color:T.text,precision:0,stepSize:1},grid:{color:T.line},title:{display:true,text:'Uploads',color:T.text}}}}}));

  // Trend read-out
  const best=byViews[0], worst=byViews[byViews.length-1];
  const rows=[
    ['Best upload', best?shortTitle(best.title,38)+' ('+fmt(best.views)+')':'—'],
    ['Lowest upload', worst?shortTitle(worst.title,38)+' ('+fmt(worst.views)+')':'—'],
    ['Active span', s.active_span_days!==undefined?Number(s.active_span_days).toFixed(1)+' days':'—'],
    ['First upload', etFull(s.first_upload_et)],
    ['Recent half avg views', s.recent_half?fmt(s.recent_half.avg_views):'—'],
    ['Earlier half avg views', s.earlier_half?fmt(s.earlier_half.avg_views):'—'],
    ['Comments (known)', fmt(s.sum_comments_known)+(s.comments_unknown_uploads?' · '+s.comments_unknown_uploads+' not shown/off':'')],
  ];
  if(anSel==='all'){
    const ranked=slugs.map(slug=>({slug,lr:A.channels[slug].summary.like_rate_pct})).filter(r=>r.lr!==null).sort((a,b)=>b.lr-a.lr);
    if(ranked.length) rows.push(['Highest like rate', chName(ranked[0].slug)+' ('+pct(ranked[0].lr,2)+')']);
  }
  document.getElementById('anInsightBody').innerHTML='<div class="ins">'+rows.map(([l,v])=>'<div><span>'+esc(l)+'</span><b>'+esc(v)+'</b></div>').join('')+'</div>';
}
function drawChannelHistory(slug){
  const snaps=(H&&H.snapshots)||[];
  const T=themeCols();
  const labels=snaps.map(s=>s.date.slice(5));
  const value=(s, key)=> slug==='all' ? (key==='views'?s.combined_views:s.combined_subscribers) : (((s.channels||{})[slug]||{})[key]);
  const add=(id, key, color)=>{
    const el=document.getElementById(id); if(!el || !snaps.length) return;
    anCharts.push(new Chart(el,{type:'line',data:{labels, datasets:[{label:key, data:snaps.map(s=>value(s,key)), borderColor:color, backgroundColor:color+'33', tension:.25, fill:true, pointRadius:3}]}, options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:T.text},grid:{color:T.line}},y:{ticks:{color:T.text},grid:{color:T.line}}}}}));
  };
  add('anHistViews','views','#22d3ee');
  add('anHistSubs','subscribers','#7c5cff');
}
