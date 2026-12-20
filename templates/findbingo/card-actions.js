(function(){
// Calendar and share buttons on bingo cards (December 19, 2026). Calendar only for a game that runs every week with a
// posted start time (ul.sessions[data-weekly] li[data-day][data-start]); the file holds what the card says and nothing more.
var DAYS=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],BY=['SU','MO','TU','WE','TH','FR','SA'];
function p2(n){return (n<10?'0':'')+n}
function clock(t){var h=+t.slice(0,2),m=+t.slice(3,5);if(h===12&&!m)return 'noon';var ap=h<12?'a.m.':'p.m.';return (h%12||12)+(m?':'+p2(m):'')+' '+ap}
function stamp(d,t){return d.getFullYear()+p2(d.getMonth()+1)+p2(d.getDate())+'T'+t.replace(':','')+'00'}
function esc(s){return String(s).replace(/\\/g,'\\\\').replace(/;/g,'\\;').replace(/,/g,'\\,').replace(/\r?\n/g,'\\n')}
function count(path){try{document.dispatchEvent(new CustomEvent('vhg:search',{detail:{path:path}}))}catch(e){}}
// The next game on this card: the soonest weekly session from now (today's counts until it starts).
function next(li){var now=new Date(),mins=now.getHours()*60+now.getMinutes(),best=null;
 li.forEach(function(x){var day=+x.dataset.day,t=x.dataset.start,st=+t.slice(0,2)*60+ +t.slice(3,5),n=(day-now.getDay()+7)%7;if(!n&&st<=mins)n=7;
  var d=new Date(now.getFullYear(),now.getMonth(),now.getDate()+n);if(!best||d<best.d||+d===+best.d&&t<best.t)best={d:d,t:t,end:x.dataset.end||'',day:day}});return best}
// A listing with its own page (findbingo.org/texas/san-antonio/bingo-barn/) shares and saves that page; others the card itself.
function details(a){var name=a.dataset.name||a.querySelector('h3,h2').textContent.trim(),ad=a.querySelector('.address'),addr=ad?ad.textContent:'',phone=a.querySelector('a[href^="tel:"]'),own=a.querySelector('a.hall-link');
 var url=a.dataset.url||(own?own.href:location.href.split('#')[0]+'#'+a.id);return {name:name,addr:addr.split(' · ')[0].trim(),phone:phone?phone.textContent.replace(/^Call /,''):'',url:url}}
// The Ohio finder draws its cards from its own records; FB_HALLS ({id: 'town/place/'}) gives each its page, linked from the name.
function ownPage(a){var p=window.FB_HALLS&&window.FB_HALLS[a.id],h=a.querySelector('h3');if(!p||!h||a.querySelector('a.hall-link'))return;
 var x=document.createElement('a');x.className='hall-link';x.href=p;while(h.firstChild)x.appendChild(h.firstChild);h.appendChild(x)}
function ics(a,g){var i=details(a),end=g.end&&g.end>g.t?g.end:'',lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//FindBingo.org//Bingo listing//EN','CALSCALE:GREGORIAN','BEGIN:VEVENT',
 'UID:'+a.id+'-'+BY[g.day]+'@findbingo.org','DTSTAMP:'+new Date().toISOString().replace(/[-:]/g,'').slice(0,15)+'Z','DTSTART:'+stamp(g.d,g.t)].concat(end?['DTEND:'+stamp(g.d,end)]:[],
 ['RRULE:FREQ=WEEKLY;BYDAY='+BY[g.day],'SUMMARY:'+esc('Bingo at '+i.name),'LOCATION:'+esc(i.addr),
 'DESCRIPTION:'+esc('Game days and times can change. Call ahead to confirm before you go.'+(i.phone?' Phone: '+i.phone+'.':'')+'\nListing: '+i.url),'URL:'+i.url,'END:VEVENT','END:VCALENDAR']);
 return lines.join('\r\n')+'\r\n'}
function google(a,g){var i=details(a),end=g.end&&g.end>g.t?g.end:g.t;
 return 'https://calendar.google.com/calendar/render?action=TEMPLATE&text='+encodeURIComponent('Bingo at '+i.name)+'&dates='+stamp(g.d,g.t)+'/'+stamp(g.d,end)
  +'&recur='+encodeURIComponent('RRULE:FREQ=WEEKLY;BYDAY='+BY[g.day])+'&location='+encodeURIComponent(i.addr)+'&details='+encodeURIComponent('Call ahead to confirm before you go.'+(i.phone?' Phone: '+i.phone+'.':'')+' Listing: '+i.url)}
function say(a,msg){var s=a.querySelector('.card-said');if(s)s.textContent=msg}
function addTo(a){ownPage(a);var row=a.querySelector('.small-links');if(!row||a.dataset.actions)return;a.dataset.actions='1';
 var li=[].slice.call(a.querySelectorAll('ul.sessions[data-weekly] li[data-day][data-start]')),g=li.length?next(li):null,html='';
 if(g)html+='<button type="button" class="card-act" data-act="ics">Add '+DAYS[g.day]+'&rsquo;s game to my calendar</button>'
  +'<a class="card-act" data-act="google" href="'+google(a,g).replace(/&/g,'&amp;').replace(/"/g,'&quot;')+'" target="_blank" rel="noopener noreferrer">Google Calendar ↗</a>';
 html+='<button type="button" class="card-act" data-act="share">Share this game</button><span class="card-said" role="status" aria-live="polite"></span>';
 row.insertAdjacentHTML('afterbegin',html);
 row.addEventListener('click',function(e){var b=e.target.closest('[data-act]');if(!b)return;var i=details(a);
  if(b.dataset.act==='google'){count('bingo-card/google-calendar');return}
  if(b.dataset.act==='ics'){var cur=next(li),blob=new Blob([ics(a,cur)],{type:'text/calendar;charset=utf-8'}),u=URL.createObjectURL(blob),x=document.createElement('a');
   x.href=u;x.download='bingo-'+a.id+'.ics';document.body.appendChild(x);x.click();x.remove();setTimeout(function(){URL.revokeObjectURL(u)},4000);
   say(a,'Calendar file ready: '+DAYS[cur.day]+'s at '+clock(cur.t)+', starting '+cur.d.toLocaleDateString('en-US',{month:'long',day:'numeric'})+'. Open it to add the game.');count('bingo-card/calendar');return}
  var text='Bingo at '+i.name+(i.addr?', '+i.addr:'');
  if(navigator.share){navigator.share({title:'Bingo at '+i.name,text:text,url:i.url}).then(function(){count('bingo-card/share')},function(){});return}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(i.url).then(function(){say(a,'Link copied. Paste it in a text or post.');count('bingo-card/share')},function(){say(a,'Copy this link: '+i.url)});return}
  say(a,'Copy this link: '+i.url)})}
window.fbCardActions=function(){[].forEach.call(document.querySelectorAll('main article[id]:not(.state-card)'),function(a){if(a.querySelector('h3,h2'))addTo(a)})};
window.fbCardActions();
// Lists drawn after a search (the Ohio finder) get the buttons too.
var main=document.querySelector('main'),soon=0;if(main&&window.MutationObserver)new MutationObserver(function(){if(!soon)soon=setTimeout(function(){soon=0;window.fbCardActions()},0)}).observe(main,{childList:true,subtree:true})})();
