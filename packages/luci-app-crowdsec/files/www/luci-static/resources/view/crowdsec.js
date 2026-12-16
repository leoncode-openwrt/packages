'use strict';
'require view';
'require rpc';
'require ui';
'require poll';

const api = (method, params = []) => rpc.declare({ object: 'luci.crowdsec', method, params, reject: true });
const statusCall = api('status'), blocks = api('blocks', ['query', 'origin', 'page']);
const alerts = api('alerts'), capi = api('capi');
const ban = api('ban', ['ip', 'duration']), unban = api('unban', ['id']);
const text = v => document.createTextNode(String(v ?? '–'));
const button = (label, action, style = '') => E('button', {
 'type': 'button', 'class': 'cbi-button ' + style, 'click': action
}, text(label));
const options = entries => E('select', {'class':'cbi-input-select'},
 entries.map(([value, name]) => E('option', {value}, text(name))));
const number = n => n == null ? '–' : n.toLocaleString('de-DE');
function duration(s) {
 return s.replace(/\.\d+s$/, 's').replace(/(\d+)h/, (_, h) =>
  (+h >= 24 ? Math.floor(h / 24) + ' T ' : '') + (+h % 24) + ' h ')
  .replace(/(\d+)m/, '$1 min ').replace(/(\d+)s/, '$1 s');
}
function table(headers, rows, empty) {
 return E('div', {style:'overflow-x:auto;max-width:100%'}, E('table', {'class':'table'}, [
  E('tr', {'class':'tr table-titles'}, headers.map(h => E('th', {'class':'th'}, text(h)))),
  ...(rows.length ? rows.map(row => E('tr', {'class':'tr'}, row.map((v,i) =>
   E('td', {'class':'td', 'data-title':headers[i], 'style':'overflow-wrap:anywhere'},
    v instanceof Node ? v : text(v || '–'))))) :
   [E('tr', {'class':'tr placeholder'}, E('td', {colspan:headers.length}, E('em', {}, text(empty))))])
 ]));
}
function check(data) {
 if (!data || data.error) throw new Error(data?.error || 'Keine Antwort von CrowdSec.');
 return data;
}
function notify(e) { ui.addNotification(null, E('p', {}, text(e.message)), 'error'); }

return view.extend({
 handleSave: null, handleSaveApply: null, handleReset: null,
 render() {
  const writable = L.hasViewPermission();
  const summary = E('div'), listing = E('div'), history = E('div');
  const search = E('input', {type:'search', 'class':'cbi-input-text', maxlength:100,
   'aria-label':'Sperren durchsuchen', placeholder:'IP, Grund oder Ländercode'});
  const origin = options([['','Alle Quellen'],['CAPI','Community'],['crowdsec','Lokale Erkennung'],['cscli','Manuell']]);
  const count = E('strong', {}, '…'), community = E('span', {}, '…');
  const central = E('span', {}, 'Wird geprüft …');
  let page = 0, query = '', seq = 0;
  async function health() {
   const s = check(await statusCall());
   const last = Date.parse(s.pull);
   const state = !last ? 'Kein Abruf bekannt' : (Date.now() - last < 90000 ? 'Aktiv' : 'Abruf überfällig') +
    ' · ' + new Date(last).toLocaleTimeString('de-DE');
   summary.replaceChildren(table(['Komponente','Status'], [
    ['Lokale API', s.engine ? 'Erreichbar' : 'Nicht erreichbar'],
    ['Firewall-Bouncer · letzter Abruf', state], ['Community-API',central],
    ['Aktive Sperren', E('span', {}, [count, text(' · davon Community '),community])]
   ]), table(['Protokoll','Geprüfte Pakete','Verworfene Pakete'],
    [['IPv4',number(s.crowdsecSeen),number(s.crowdsecDrop)],
     ['IPv6',number(s.crowdsec6Seen),number(s.crowdsec6Drop)]]));
  }
  async function connection() {
   central.textContent = 'Wird geprüft …';
   try { central.textContent = (await capi()).connected ? 'Erreichbar' : 'Nicht erreichbar'; }
   catch (e) { central.textContent = 'Prüfung fehlgeschlagen'; }
  }
  async function incidents() {
   const data = check(await alerts());
   history.replaceChildren(table(['Zeit (UTC)','Adresse','Land','Grund','Entscheidungen'],
    data.rows.map(([ts,...rest]) => [ts.slice(0,19),...rest]), 'Keine Vorfälle erfasst.'));
  }
  function dialog(row) {
   const ip = E('input', {type:'text', 'class':'cbi-input-text', placeholder:'IPv4 oder IPv6', maxlength:45});
   const ttl = options([['15m','15 Minuten'],['1h','1 Stunde'],['4h','4 Stunden'],['24h','24 Stunden']]);
   const error = E('p', {'class':'alert-message error',hidden:true});
   const cancel = button('Abbrechen', () => ui.hideModal());
   const apply = button(row ? 'Sperre aufheben' : 'Sperren', async () => {
    apply.disabled = cancel.disabled = true;
    try {
     const result = check(await (row ? unban(Number(row[0])) : ban(ip.value.trim(),ttl.value)));
     if (!result.ok) throw new Error('Keine Bestätigung erhalten.');
    } catch (e) {
     error.hidden = false; error.textContent = e.message;
     apply.disabled = cancel.disabled = false; return;
    }
    ui.hideModal();
    ui.addNotification(null,E('p',{},'Entscheidung gespeichert. Die Firewall übernimmt sie beim nächsten Abruf.'),'info');
    refresh();
   }, 'cbi-button-negative');
   ui.showModal(row ? 'Sperre aufheben' : 'IP-Adresse sperren', [
    ...(row ? [E('p',{},text('Sperre für ' + row[1] + ' aus ' + row[3] + ' aufheben?')),
     E('p',{},'Weitere Sperren derselben Adresse bleiben bestehen.')] :
     [E('p',{},'Nur öffentliche Einzeladressen. Die Sperre gilt für neue Verbindungen vom WAN.'),
      E('label',{},[text('IP-Adresse '),ip]), E('p',{},E('label',{},[text('Dauer '),ttl]))]),
    error,E('div',{'class':'right'},[cancel,text(' '),apply])
   ]);
  }
  async function loadPage(n) {
   const id = ++seq;
   listing.setAttribute('aria-busy','true');
   try {
    const data = check(await blocks(query,origin.value,n));
    if (seq !== id) return;
    if (n && !data.rows.length) return loadPage(0);
    page = n;
    count.textContent = number(data.total); community.textContent = number(data.community);
    const prev = button('Zurück', () => loadPage(page - 1));
    const next = button('Weiter', () => loadPage(page + 1));
    prev.disabled = !page; next.disabled = (page + 1)*50 >= data.found;
    const columns = ['Adresse','Land','Quelle','Grund','Restdauer'];
    if (writable) columns.push('Aktion');
    listing.replaceChildren(table(columns, data.rows.map(row => {
     const cells = [row[1],row[2],row[3],row[4],duration(row[5])];
     if (writable) cells.push(button('Aufheben', () => dialog(row), 'cbi-button-remove'));
     return cells;
    }), 'Keine passenden Sperren.'), E('div',{'class':'right'},[
     text((data.found ? (page*50+1)+'–'+(page*50+data.rows.length)+' / ' : '')+number(data.found)+ ' Treffer '),
     prev,text(' '),next]));
   } catch(e) { if (id === seq) { listing.textContent = 'Sperrliste nicht verfügbar.'; notify(e); } }
   finally { if (id === seq) listing.removeAttribute('aria-busy'); }
  }
  function refresh() { return Promise.all([health(),incidents(),loadPage(page)]).catch(notify); }
  function filter() { query = search.value.trim(); return loadPage(0); }
  search.addEventListener('keydown', e => { if (e.key === 'Enter') {e.preventDefault();filter();} });
  origin.addEventListener('change',filter);
  const controls = [search,origin,button('Suchen',filter,'cbi-button-action'),
   button('Zurücksetzen',()=> {search.value = origin.value = ''; filter();})];
  if (writable) controls.push(button('IP-Adresse sperren',()=>dialog(), 'cbi-button-add'));
  const section = (name, children) => E('div', {'class':'cbi-section'},[E('h3',{},name),...children]);
  const root = E('div',{},[E('h2',{},'CrowdSec'),
   section('Übersicht',[summary,E('p',{'class':'cbi-section-descr'},
    'Paketzähler seit dem letzten Start des Bouncers. Eine gelistete Adresse hat nicht unbedingt eine Verbindung versucht.'),
    button('Aktualisieren',()=>Promise.all([refresh(),connection()]),'cbi-button-action')]),
   section('Sperrliste',[E('div',{style:'display:flex;flex-wrap:wrap;gap:.5em;margin-bottom:1em'},controls),listing]),
   section('Letzte 50 Vorfälle',[history])]);
  refresh(); connection();
  poll.add(() => health().catch(() => { summary.textContent = 'Status nicht verfügbar.'; }),15);
  return root;
 }
});
