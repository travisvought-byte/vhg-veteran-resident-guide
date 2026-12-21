// Office cards end with directions only where the record publishes a street address, and switching state in place
// points "Start here" at that state's VA locations (December 19, 2026; scripts/state_start.py, assets/guide-runtime.js).
const assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
const {JSDOM}=require(process.env.GUIDE_JSDOM||'jsdom');
const root=path.resolve(__dirname,'..');
const editions=fs.readdirSync(root+'/assets/editions').filter(f=>f.endsWith('.js')).sort().map(f=>fs.readFileSync(root+'/assets/editions/'+f,'utf8')).join('\n')+'\n';
const dom=new JSDOM(fs.readFileSync(root+'/index.html','utf8'),{url:'https://example.org/',runScripts:'outside-only',pretendToBeVisual:true});
dom.window.HTMLElement.prototype.scrollIntoView=function(){};
dom.window.eval(editions+fs.readFileSync(root+'/assets/guide.js','utf8'));
const d=dom.window.document,change=(id,value)=>{const n=d.getElementById(id);n.value=value;n.dispatchEvent(new dom.window.Event('change'))};
const va=d.querySelector('#start-here [data-start-va]');
assert.equal(va.getAttribute('href'),'va-locations/','the front page links every state');
for(const [state,county,want] of [['CO','Adams','11860 Pecos Street, Suite 2300, Westminster, CO 80234'],['TX','Bosque','110 S. Main St., Meridian, TX 76665'],['MI','Wayne','400 Monroe, Suite 405, Detroit, MI 48226'],['MI','Clinton',null]]){
  change('edition-state',state);change('county',county);
  const card=d.querySelector('#county-panel .office-card');assert(card,state+' office card');
  const link=card.querySelector('a.directions');
  if(want===null)assert(!link,state+': no address, no directions');
  else{assert.equal(new URL(link.href).searchParams.get('destination'),want,state+' directions');assert(card.textContent.includes(want.split(',')[0]),state+' address shown');assert.equal(link.target,'_blank')}
  assert(card.querySelector('a.phone[href^="tel:"]'),state+' tap to call');
  // Every card links the office's own page (scripts/build_county_pages.py), with or without a street address.
  const own=card.querySelector('a.office-page');assert(own,state+' office page link');
  assert.equal(own.getAttribute('href'),'counties/'+state.toLowerCase()+'/'+county.toLowerCase()+'-county.html',state+' office page');assert(fs.existsSync(root+'/'+own.getAttribute('href')),state+' office page exists');
  assert.equal(va.getAttribute('href'),'va-locations/'+state.toLowerCase()+'/',state+' VA locations');
}
console.log('PASS: office directions from published street addresses only, tap-to-call and the office’s own page on every card, Start here follows the state.');
