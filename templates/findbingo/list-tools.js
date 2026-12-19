(function(){
// Find Bingo's state, town and day pages (December 19, 2026), from what event finders do: each weekly card says when its
// next game is, a "Coming up next" box lists the soonest games with a posted start time, and the list can be put in
// order by the next game or, with the visitor's yes, by distance from them. Everything is worked out on the device from
// the cards on the page (ul.sessions[data-weekly] li[data-day][data-start], data-pm-lat/lon); nothing is sent anywhere.
var list=document.getElementById('listings');if(!list||!document.querySelectorAll)return;
var DAYS=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
var cards=[].slice.call(list.querySelectorAll('article[id]'));if(!cards.length)return;
function p2(n){return (n<10?'0':'')+n}
function mins(t){return +t.slice(0,2)*60+ +t.slice(3,5)}
function clock(t){var h=+t.slice(0,2),m=+t.slice(3,5);if(h===12&&!m)return 'noon';if(!h&&!m)return 'midnight';return (h%12||12)+(m?':'+p2(m):'')+' '+(h<12?'a.m.':'p.m.')}
function count(path){try{document.dispatchEvent(new CustomEvent('vhg:search',{detail:{path:'bingo-list/'+path}}))}catch(e){}}
// The soonest weekly game on a card. A game with a start time counts as on until its end time, or three hours after it
// starts; a day with no posted time counts until 5 p.m. (the finder's rule). key sorts: minutes from the start of today.
// usual: any listed day, also on cards whose games skip some weeks (for the order only, never for a promised date).
function next(a,usual){var now=new Date(),nm=now.getHours()*60+now.getMinutes(),best=null;
 [].forEach.call(a.querySelectorAll(usual?'ul.sessions li[data-day]':'ul.sessions[data-weekly] li[data-day]'),function(li){var day=+li.dataset.day;if(!(day>=0&&day<=6))return;
  var t=/^\d\d:\d\d$/.test(li.dataset.start||'')?li.dataset.start:'',e=/^\d\d:\d\d$/.test(li.dataset.end||'')?li.dataset.end:'',st=t?mins(t):0,
   end=t?(e?(mins(e)<=st?mins(e)+1440:mins(e)):st+180):1020,n=(day-now.getDay()+7)%7;if(!n&&end<=nm)n=7;
  var on=!n&&!!t&&st<=nm,key=n*1440+(t?st:1020);if(!best||key<best.key)best={key:key,n:n,t:t,on:on,day:day}});
 if(best){var d=new Date(now.getFullYear(),now.getMonth(),now.getDate()+best.n);best.date=d}return best}
function when(g){if(g.on)return 'On now, started '+clock(g.t);
 var d=g.n===0?'Today':g.n===1?'Tomorrow':DAYS[g.day]+', '+g.date.toLocaleDateString('en-US',{month:'short',day:'numeric'});return d+(g.t?', '+clock(g.t):'')}
function name(a){var h=a.querySelector('h3,h2');return h?h.textContent.trim():''}
function town(a){var w=a.querySelector('.where');return w?w.textContent.replace(/About \d+ miles? away|Under 1 mile away/,'').trim():''}
var games={},days={};
cards.forEach(function(a){var u=next(a,true);if(u)days[a.id]=u.key;var g=next(a);if(!g)return;games[a.id]=g;var box=a.querySelector('.when');if(!box||a.querySelector('.next-game'))return;
 var p=document.createElement('p');p.className='next-game';var b=document.createElement('strong');b.textContent=(g.t?'Next game: ':'Next bingo day: ');
 p.appendChild(b);p.appendChild(document.createTextNode(when(g)));box.insertBefore(p,box.firstChild)});
// "Coming up next": the soonest games with a posted start time, each a link to its card.
var up=document.getElementById('up-next');
if(up){var soon=cards.filter(function(a){return games[a.id]&&games[a.id].t}).sort(function(a,b){return games[a.id].key-games[b.id].key}).slice(0,5),ol=up.querySelector('ol');
 if(soon.length&&ol){soon.forEach(function(a){var li=document.createElement('li'),x=document.createElement('a'),w=town(a),s=document.createElement('span');
   x.href='#'+a.id;x.textContent=name(a);s.className='up-when';s.textContent=when(games[a.id]);li.appendChild(s);li.appendChild(document.createTextNode(' '));li.appendChild(x);
   if(w)li.appendChild(document.createTextNode(' · '+w));ol.appendChild(li)});up.hidden=false;
  up.addEventListener('click',function(e){if(e.target.closest('a'))count('up-next')})}}
// Today's weekday in the "bingo by day" links.
var today=DAYS[new Date().getDay()];
[].forEach.call(document.querySelectorAll('.weekdays a'),function(a){if(a.textContent.trim().indexOf(today)!==0||a.querySelector('.today-tag'))return;
 var t=document.createElement('span');t.className='today-tag';t.textContent='Today';a.appendChild(document.createTextNode(' '));a.appendChild(t)});
// The order buttons.
var bar=document.getElementById('list-sort');if(!bar)return;
var status=document.getElementById('sort-status'),near=bar.querySelector('[data-sort="near"]'),sorted=null,mode='',spot=null;
var orig=cards.map(function(a){return {a:a,parent:a.parentNode}});
var blocks=[];orig.forEach(function(o){var b=o.parent;while(b&&b.parentNode!==list)b=b.parentNode;if(b&&blocks.indexOf(b)<0)blocks.push(b)});
var hasPoint=cards.some(function(a){return a.hasAttribute('data-pm-lat')});
if(near&&(!hasPoint||!navigator.geolocation))near.hidden=true;
if(!cards.some(function(a){return a.id in days})){var s=bar.querySelector('[data-sort="soon"]');if(s)s.hidden=true}
if([].every.call(bar.querySelectorAll('button[data-sort]:not([data-sort=""])'),function(b){return b.hidden}))return;
bar.hidden=false;
function say(msg){if(status)status.textContent=msg}
function press(m){[].forEach.call(bar.querySelectorAll('button[data-sort]'),function(b){b.setAttribute('aria-pressed',String(b.dataset.sort===m))})}
function miles(a,b){var r=Math.PI/180,x=Math.sin((b[0]-a[0])*r/2),y=Math.sin((b[1]-a[1])*r/2),h=x*x+Math.cos(a[0]*r)*Math.cos(b[0]*r)*y*y;return 7917.6*Math.asin(Math.min(1,Math.sqrt(h)))}
function clearMiles(){[].forEach.call(list.querySelectorAll('.dist-tag'),function(t){t.remove()})}
function restore(){if(!sorted)return;orig.forEach(function(o){o.parent.appendChild(o.a)});sorted.remove();sorted=null;blocks.forEach(function(b){b.hidden=false})}
function order(rank,m){restore();var rows=cards.slice().sort(function(a,b){return rank(a)-rank(b)||name(a).localeCompare(name(b))});
 sorted=document.createElement('div');sorted.className='grid';sorted.id='sorted-list';blocks[0].parentNode.insertBefore(sorted,blocks[0]);
 rows.forEach(function(a){sorted.appendChild(a)});blocks.forEach(function(b){b.hidden=true});mode=m;press(m)}
function usual(){restore();clearMiles();mode='';press('');say('')}
bar.addEventListener('click',function(e){var b=e.target.closest('button[data-sort]');if(!b)return;var m=b.dataset.sort;
 if(!m){usual();count('sort/usual');return}
 if(m==='soon'){clearMiles();order(function(a){return a.id in days?days[a.id]:1e9},'soon');say('The list now goes day by day, starting with today’s games. Some games skip dates, so check each listing and call ahead.');count('sort/soon');return}
 say('Asking your browser where you are…');
 navigator.geolocation.getCurrentPosition(function(pos){var me=[pos.coords.latitude,pos.coords.longitude],d={};clearMiles();
  cards.forEach(function(a){if(!a.hasAttribute('data-pm-lat'))return;var at=[+a.getAttribute('data-pm-lat'),+a.getAttribute('data-pm-lon')];if(!isFinite(at[0])||!isFinite(at[1]))return;
   d[a.id]=miles(me,at);var w=a.querySelector('.where');if(w){var t=document.createElement('strong'),m=Math.round(d[a.id]);t.className='dist-tag';
    t.textContent=m<1?'Under 1 mile away':m===1?'About 1 mile away':'About '+m+' miles away';w.appendChild(document.createTextNode(' '));w.appendChild(t)}});
  order(function(a){return a.id in d?d[a.id]:1e9},'near');say('The list now starts with the closest place to you, as the crow flies. Your location stays on this device.');count('sort/near')},
 function(){say('Your browser did not share your location, so the list is unchanged. You can type your ZIP code at the top instead.')},{maximumAge:600000,timeout:15000})});
// A county link or a link to a card while the list is reordered: put the usual order back for county links.
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href^="#county-"],a[href^="#town-"]');if(a&&mode)usual()});
})();
