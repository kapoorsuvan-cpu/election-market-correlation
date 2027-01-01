'use strict';
const $=id=>document.getElementById(id),fmt=(v,d=2)=>v==null?'—':v.toFixed(d).replace(/^-0\.00$/,'0.00'),
  pv=v=>v==null?'—':v<.001?'&lt;0.001':fmt(v,3),opt=(v,s)=>'<option value="'+v+'">'+s+'</option>',
  colors=['#006f68','#c75a14','#7350b5'],fill=(el,html)=>$(el).innerHTML=html;
const names={AK:'Alaska',AL:'Alabama',AR:'Arkansas',CO:'Colorado',DE:'Delaware',FL:'Florida',GA:'Georgia',IA:'Iowa',ID:'Idaho',IL:'Illinois',KS:'Kansas',KY:'Kentucky',LA:'Louisiana',MA:'Massachusetts',ME:'Maine',MI:'Michigan',MN:'Minnesota',MS:'Mississippi',MT:'Montana',NC:'North Carolina',NE:'Nebraska',NH:'New Hampshire',NJ:'New Jersey',NM:'New Mexico',OH:'Ohio',OK:'Oklahoma',OR:'Oregon',RI:'Rhode Island',SC:'South Carolina',SD:'South Dakota',TN:'Tennessee',TX:'Texas',VA:'Virginia',WV:'West Virginia',WY:'Wyoming',S:'Senate control',H:'House control'};
const label=k=>names[k]||k.slice(0,2)+'–'+k.slice(2);
const sections=[...document.querySelectorAll('section')];
sections.forEach((s,i)=>{
 s.querySelector('h2').insertAdjacentHTML('afterbegin','<span>'+(i+1)+'</span>');
 $('toc').insertAdjacentHTML('beforeend','<a href="#'+s.id+'"><span>'+(i+1)+'</span>'+s.dataset.title+'</a>');
});
function spy(){
 let i=sections.filter(s=>s.getBoundingClientRect().top<140).length-1;
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-5)i=sections.length-1;
 [...$('toc').children].forEach((a,j)=>a.classList.toggle('active',j===Math.max(0,i)));
}
addEventListener('scroll',spy,{passive:true});spy();
function table(id,cols,rows){
 const tr=(r,t)=>'<tr>'+r.map(v=>'<'+t+'>'+v+'</'+t+'>').join('')+'</tr>';
 fill(id,'<div class="wrap"><table><thead>'+tr(cols,'th')+'</thead><tbody>'+rows.map(r=>tr(r,'td')).join('')+'</tbody></table></div>');
}
function diff(x){return x.slice(1).map((v,i)=>v==null||x[i]==null?null:v-x[i])}
function stat(x,y){
 let n=0,a=0,b=0,ab=0,aa=0,bb=0;
 for(let i=0;i<x.length;i++){
  let u=x[i],v=y[i];if(u==null||v==null)continue;
  n++;a+=u;b+=v;ab+=u*v;aa+=u*u;bb+=v*v;
 }
 const z=ab-a*b/n,den=Math.sqrt((aa-a*a/n)*(bb-b*b/n));
 return [n>=20&&den>1e-10?z/den:null,n>=20?z/(n-1):null,n];
}
function plot(id,dates,series,unit,bar=false){
 const host=$(id),w=Math.max(280,host.clientWidth||650),h=w<500?238:273,l=46,r=w-14,b=h-31,top=14,
  vals=series.flatMap(s=>s[1]).filter(v=>v!=null),min=Math.min(...vals),max=Math.max(...vals);
 let step=[.1,.2,.25,.5,1,2,5,10,15,20,25].find(a=>a>=((bar?max:max-min)/5))||25;
 let lo=bar?0:Math.floor(min/step)*step,hi=Math.ceil(max/step)*step;
 if(!vals.length||lo===hi){lo=0;hi=100;step=20}
 let N=dates.length,dx=(r-l)/(bar?N:N-1),X=i=>l+(i+(bar?.5:0))*dx,Y=v=>b-(b-top)*(v-lo)/(hi-lo);
 let line=(x,y,x2,y2,c)=>'<line x1="'+x+'" x2="'+x2+'" y1="'+y+'" y2="'+y2+'" stroke="'+c+'"/>',
 txt=(x,y,t,a='middle')=>'<text text-anchor="'+a+'" x="'+x+'" y="'+y+'">'+t+'</text>';
 let g='';
 for(let i=lo;i<hi+step*.01;i+=step)g+=line(l,Y(i),r,Y(i),Math.abs(i)<1e-6?'#8998a4':'#dce3e6')+txt(l-7,Y(i)+4,+i.toFixed(2)+unit,'end');
 let ticks=bar?N:w<480?4:7;
 for(let j=0;j<ticks;j++){
  let i=Math.round(j*(N-1)/(ticks-1));
  g+=txt(X(i),b+21,dates[i],bar?'middle':j===0?'start':j===ticks-1?'end':'middle');
 }
 series.forEach(([name,vs],j)=>{
  if(bar&&j===0){vs.forEach((v,i)=>g+='<rect x="'+(X(i)-dx*.33)+'" y="'+Y(v)+'" width="'+dx*.66+'" height="'+(b-Y(v))+'" fill="'+colors[j]+'"/>');return}
  let d='';
  vs.forEach((v,i)=>{if(v!=null)d+=(vs[i-1]==null?'M':'L')+X(i)+' '+Y(v)+' ';});
  g+='<path d="'+d+'" fill="none" stroke="'+colors[j]+'" stroke-width="2.5" stroke-linejoin="round" '+(j===2?'stroke-dasharray="6 3"':'')+'/>';
  vs.forEach((v,i)=>{if(v!=null&&(bar||vs[i+1]==null||vs[i-1]==null))g+='<circle cx="'+X(i)+'" cy="'+Y(v)+'" r="3" fill="'+colors[j]+'"/>'});
 });
 host.innerHTML='<div class="legend">'+series.map(([s],j)=>'<span><i style="background:'+colors[j]+'"></i>'+s+'</span>').join('')+'</div><svg role="img" tabindex="0" aria-label="'+series.map(a=>a[0]).join(', ')+'. Use left and right arrows for values." viewBox="0 0 '+w+' '+h+'">'+g+'<path class="cursor" stroke="#657686" stroke-dasharray="3 3"/></svg><div class="read" aria-live="polite"></div>';
 const svg=host.querySelector('svg');let idx=N-1;
 function show(i){
  idx=Math.max(0,Math.min(N-1,i));
  svg.querySelector('.cursor').setAttribute('d','M'+X(idx)+' '+top+' V'+b);
  host.querySelector('.read').textContent=dates[idx]+'   ·   '+series.map(([s,vs])=>s+' '+(vs[idx]==null?'—':fmt(vs[idx],2)+unit)).join('   ·   ');
 }
 svg.onpointermove=e=>show(Math.round(((e.clientX-svg.getBoundingClientRect().left)*w/svg.clientWidth-X(0))/dx));
 svg.onkeydown=e=>{if(['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();show(idx+(e.key==='ArrowRight'?1:-1))}};
 show(idx);
}
function raceOptions(){
 let s=$('chamber').value==='S',options=(s?D.s:D.h).map(k=>opt(k,label(k))).join('');
 for(const id of ['first','second'])fill(id,options);
 $('first').value=s?'ME':'CO08';$('second').value=s?'TX':'PA17';prices();
}
function prices(){
 let a=$('first').value,b=$('second').value,c=$('chamber').value,keys=[...new Set([a,b,c])];
 plot('prices',D.dates,keys.map(k=>[label(k),D.p[k]]),'%');
 let [r,v,n]=stat(diff(D.p[a]),diff(D.p[b]));
 fill('pair',label(a)+' and '+label(b)+' · '+n+' matched daily changes · Correlation '+fmt(r)+' · Covariance '+fmt(v)+' pp²');
 table('codes',['Market','Kalshi ticker','Daily quotes'],keys.map(k=>[label(k),D.t[k],D.p[k].filter(x=>x!=null).length]));
}
$('chamber').onchange=raceOptions;$('first').onchange=$('second').onchange=prices;raceOptions();
const groups=[['Senate · Selected',['GA','NC','MI','ME','OH','TX'],'S'],['House · Selected',['AZ01','CO08','ME02','MI07','PA07','PA17'],'H']];
for(let [list,c] of [[D.s,'S'],[D.h,'H']]){
 for(let i=0;i<list.length;i+=6){
  let arr=list.slice(i,i+6);groups.push([(c==='S'?'Senate':'House')+' · '+arr[0]+' – '+arr.at(-1),arr,c]);
 }
}
fill('cohort',groups.map(([title],i)=>opt(i,title)).join(''));
function matrix(){
 let [,ls,c]=groups[$('cohort').value],keys=[...ls,c],j=$('measure').selectedIndex;
 $('period').options[1].disabled=c==='H';if(c==='H')$('period').value='p';
 const data=D[$('period').value],arr=keys.map(k=>diff(data[k])),m=arr.map(x=>arr.map(y=>stat(x,y)));
 let bound=j?Math.max(.01,...m.flat().map(v=>Math.abs(v[1]))):1;
 function color(v){
  if(v==null)return '';
  let t=Math.pow(Math.min(1,Math.abs(v)/bound),.72),end=v<0?[189,84,23]:[0,107,100];
  return 'background:rgb('+[247,247,241].map((a,i)=>Math.round(a+(end[i]-a)*t)).join(',')+');color:'+(t>.64?'white':'#17252c');
 }
 let header=k=>'<th>'+(k===c?'Ctrl':k)+'</th>';
 fill('grid','<table class="matrix"><thead><tr><th></th>'+keys.map(header).join('')+'</tr></thead><tbody>'+m.map((row,u)=>'<tr>'+header(keys[u])+row.map((v,i)=>'<td style="'+color(v[j])+'"><button data-i="'+i+'" data-u="'+u+'" aria-label="'+label(keys[u])+' and '+label(keys[i])+' '+fmt(v[j])+'">'+fmt(v[j])+'</button></td>').join('')+'</tr>').join('')+'</tbody></table>');
 function point(el){
  let {u,i}=el.dataset,[r,v,n]=m[u][i];
  $('grid').querySelector('.chosen')?.classList.remove('chosen');el.classList.add('chosen');
  fill('cell',label(keys[u])+' × '+label(keys[i])+' · '+n+' changes · Correlation '+fmt(r,3)+' · Covariance '+fmt(v,4)+' pp²');
 }
 $('grid').querySelectorAll('button').forEach(b=>b.onfocus=b.onclick=()=>point(b));
 point($('grid').querySelector('[data-u="0"][data-i="1"]'));
 fill('low','−'+fmt(bound,j?2:0));fill('high','+'+fmt(bound,j?2:0));
 $('export').onclick=()=>{
   const list=[...(c==='S'?D.s:D.h),c],d=list.map(k=>diff(data[k]));
   let csv=[['Race',...list].join(','),...d.map((x,i)=>[list[i],...d.map(y=>stat(x,y)[j]?.toFixed(6)??'')].join(','))].join('\n');
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download=c+'-'+$('period').selectedOptions[0].text.split(' ')[0]+'-'+$('measure').value+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 };
}
for(let id of ['cohort','measure','period'])$(id).onchange=matrix;matrix();
fill('testRace',[D.s,D.h].map((list,i)=>'<optgroup label="'+(i?'House':'Senate')+'">'+list.map(k=>opt(k,label(k))).join('')+'</optgroup>').join(''));
function diagnostics(){
 let k=$('testRace').value,c=D.s.includes(k)?'S':'H',v=D.stats[k],r=label(k),ctrl=label(c);
 table('diagnostics',['Series','Changes','SD (pp)','ADF p, level','ADF p, change'],[k,c].map(key=>{
  let [n,sd,a,b]=D.stats[key];return [label(key),n,fmt(sd),pv(a[1]),pv(b[1])];
 }));
 table('lag',['Direction','Pairs','Coefficient','Raw p','Adjusted p'],[4,5].map(i=>{
  let z=v[i];return [i===4?r+' → '+ctrl:ctrl+' → '+r,z?.[0]??'—',fmt(z?.[1],3),pv(z?.[2]),pv(z?.[3])];
 }));
}
$('testRace').value='SD';$('testRace').onchange=diagnostics;diagnostics();
const bins=['≤44','45','46','47','48','49','50','51','52','≥53'];
fill('fitDate',Object.keys(D.fit).reverse().map(x=>opt(x,x)).join(''));
function seats(){
 let f=D.fit[$('fitDate').value];
 plot('hist',bins,[['Market',f.market],['Shared swing',f.model],['Independent',f.ind]],'%',true);
 fill('fitSummary','Best fit ρ = <b>'+fmt(f.rho)+'</b>. Root mean squared error fell from '+fmt(f.base)+' to '+fmt(f.err)+' percentage points. No value on the grid fits all quoted ranges.');
 fill('sensitivity','On '+$('fitDate').value+', changing the baseline by one seat from 34 to 35 would move the fitted correlation from '+fmt(f.rho)+' to '+fmt(f.sensitivity)+'. This checks sensitivity to a counting assumption. The closest match for each bucket can differ from the joint fit.');
 table('fitTable',['Seats','Bid–ask (%)','Fitted (%)','Independent (%)','Closest ρ','Compatible ρ'],bins.map((k,i)=>[k,fmt(f.bounds[0][i])+'–'+fmt(f.bounds[1][i]),fmt(f.model[i]),fmt(f.ind[i]),fmt(f.implied[i]),D.extra.seats[$('fitDate').value].sets[i].map(([a,b])=>a===b?fmt(a):fmt(a)+'–'+fmt(b)).join(', ')||'None']));
}
$('fitDate').onchange=seats;seats();
const seatGap=values=>fmt(values[8]-values[7]);
table('seatGaps',['Close','Market gap (pp)','Model gap (pp)'],
 Object.entries(D.fit).map(([day,f])=>[day,seatGap(f.market),seatGap(f.model)]));
table('wave',['House / Senate','November 2 midpoint'],[['Democratic / Democratic','DD'],['Democratic / Republican','DR'],['Republican / Democratic','RD'],['Republican / Republican','RR'],['At least 215 D / 48 D','KXBLUETRICKLECOMBO'],['At least 218 D / 49 D','KXBLUEWAVECOMBO'],['At least 235 D / 51 D','KXBLUETSUNAMICOMBO'],['At least 240 D / 54 D','KXMEGATSUNAMICOMBO']].map(([a,k])=>[a,fmt(D.last[k])+'%']));
table('house',['Democratic House seats','November 2 midpoint'],[210,212,216,220,224,228,232,236,240,244,248,249].map(k=>[k===210?'≤209':k===249?'≥250':(k-2)+'–'+(k+1),fmt(D.last['house'+k])+'%']));
const N=D.nn;
const modelNames=['No change','Prices only','X + news tone','YouTube tone','All tone','YouTube tone + transcripts','All tone + transcript and news embeddings','Three-source embeddings','All tone + all embeddings','Embeddings + race prices','Embeddings + all market inputs'];
const order=[7,9,10,8,5,6,3,2,4,1,0];
fill('forecastModel',order.map(i=>opt(i,modelNames[i])).join(''));
function forecast(){
 const i=Number($('forecastModel').value), runs=N[$('training').value];
 const lines=[['Observed',N.obs],[modelNames[i],runs[i].pred]];
 if(i!==3)lines.push(['YouTube tone',runs[3].pred]);
 plot('forecast',D.dates.slice(-N.test),lines,'');
}
$('training').onchange=forecast;
$('forecastModel').onchange=forecast;
function tone(){plot('tone',D.dates,[['X tone',N.tone],['Headline tone',N.press],['YouTube tone',N.videoTone]],'')}
forecast();
$('tone').parentElement.ontoggle=()=>{if($('tone').clientWidth)tone()};
table('errors',['Forecast','Fixed','Weekly'],order.map(i=>[modelNames[i],fmt(N.fixed[i].mae,3),fmt(N.weekly[i].mae,3)]));
let previous=innerWidth;
addEventListener('resize',()=>{if(innerWidth!==previous){previous=innerWidth;prices();seats();forecast();if($('tone').clientWidth)tone()}});
fill('venueRace',Object.keys(V.stats).map(k=>opt(k,label(k))).join(''));
function venue(){
 let k=$('venueRace').value,[days,n,r,gap]=V.stats[k];
 plot('venueChart',D.dates.slice(-33),[['Kalshi',V.kalshi[k]],['Polymarket',V.prices[k]]],'%');
 fill('venueText',days+' paired prices · '+fmt(gap)+' pp average gap · Correlation of daily changes across exchanges '+fmt(r)+' · <a href="https://polymarket.com/event/'+V.slugs[k]+'">Contract rules ↗</a>');
}
$('venueRace').onchange=venue;venue();
addEventListener('resize',venue);
table('venueTable',['Race','Changes','Gap (pp)','Kalshi r','Polymarket r'],Object.entries(V.stats).filter(([k])=>k!=='S').map(([k,[days,n,r,gap,a,b]])=>[label(k),n,fmt(gap),fmt(a),fmt(b)]));
function rolling(){
 const n=$('windowDays').value;
 plot('rolling',D.dates.slice(-D.extra.S[n].length),[['Senate',D.extra.S[n]],['House',D.extra.H[n]]],'');
}
$('windowDays').onchange=rolling;addEventListener('resize',rolling);rolling();
table('filters',['Senate sample','Median r','Pairs'],D.extra.filters.map(([v,n],i)=>[['All available','Exclude consecutive flat moves','Exclude all flat moves','Complete histories','Active, narrow quotes'][i],fmt(v,3),n]));
const sources=[
 ['Oct 7 · Pennsylvania poll','https://poll.qu.edu/poll-release?releaseid=3970'],
 ['Oct 13 · Georgia debate','https://www.gpb.org/news/2026/10/13/ossoff-and-collins-exchange-fire-in-heated-debate'],
 ['Oct 15 · Maine debate','https://video.mainepublic.org/video/us-senate-debate-61dc0o/'],
 ['Oct 24 · Obama rallies','https://www.pbs.org/video/october-26-2026-pbs-news-hour-full-episode-1792987243/'],
 ['Oct 28 · Fed announcement','https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm']];
table('events',['Event','Before','After','Shift','As large or larger'],D.extra.events.map(([a,b,d,r],i)=>['<a href="'+sources[i][1]+'">'+sources[i][0]+'</a>',fmt(a),fmt(b),fmt(d),fmt(r*100,1)+'%']));
table('validation',['Date','Independent','Fitted','Held out','Score (ind.)','Score (fit)'],Object.entries(D.fit).map(([k,f])=>[k,...[f.base,f.err,D.extra.seats[k].held,...f.score].map(x=>fmt(x))]));

table('consistency',['Close','Bid sum','Minimum reduction','All 45 fit?'],
 Object.entries(D.fit).sort(([,a],[,b])=>a.close.localeCompare(b.close)).map(([day,f])=>{
  const bid=f.bounds[0].reduce((a,b)=>a+b,0);
  return [day,fmt(bid,1)+'%',fmt(Math.max(0,bid-100),1)+' pp',f.consistent?'Yes':'No'];
 }));
