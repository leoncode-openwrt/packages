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
const number = n => n == null ? '–' : n.toLocaleString();
function duration(s) {
 return s.replace(/\.\d+s$/, 's').replace(/(\d+)h/, (_, h) =>
  (+h >= 24 ? Math.floor(h / 24) + ' d ' : '') + (+h % 24) + ' h ')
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
 if (!data || data.error) throw new Error((data?.error === 'invalid' ? _('Enter a public IP address and a valid duration.') : data?.error ? _('CrowdSec request failed. Check the service and logs.') : null) || _('No response from CrowdSec.'));
 return data;
}
function notify(e) { ui.addNotification(null, E('p', {}, text(e.message)), 'error'); }

return view.extend({
 handleSave: null, handleSaveApply: null, handleReset: null,
 render() {
  const writable = L.hasViewPermission();
  const summary = E('div'), listing = E('div'), history = E('div');
  const search = E('input', {type:'search', 'class':'cbi-input-text', maxlength:100,
   'aria-label':_('Search bans'), placeholder:_('IP, reason or country code')});
  const origin = options([['',_('All sources')],['CAPI','Community'],['crowdsec',_('Local detection')],['cscli',_('Manual')]]);
  const count = E('strong', {}, '…'), community = E('span', {}, '…');
  const central = E('span', {}, _('Checking…'));
  let page = 0, query = '', seq = 0;
  async function health() {
   const s = check(await statusCall());
   const last = Date.parse(s.pull);
   const state = !last ? _('No pull recorded') : (Date.now() - last < 90000 ? _('Active') : _('Pull overdue')) +
    ' · ' + new Date(last).toLocaleTimeString();
   summary.replaceChildren(table([_('Component'),'Status'], [
    [_('Local API'), s.engine ? _('Reachable') : _('Unreachable')],
    [_('Firewall bouncer · last pull'), state], [_('Community API'),central],
    [_('Active bans'), E('span', {}, [count, text(' · ' + _('Community bans') + ' '),community])]
   ]), table([_('Protocol'),_('Packets checked'),_('Packets dropped')],
    [['IPv4',number(s.crowdsecSeen),number(s.crowdsecDrop)],
     ['IPv6',number(s.crowdsec6Seen),number(s.crowdsec6Drop)]]));
  }
  async function connection() {
   central.textContent = _('Checking…');
   try { central.textContent = (await capi()).connected ? _('Reachable') : _('Unreachable'); }
   catch (e) { central.textContent = _('Check failed'); }
  }
  async function incidents() {
   const data = check(await alerts());
   history.replaceChildren(table([_('Time (UTC)'),_('Address'),_('Country'),_('Reason'),_('Decisions')],
    data.rows.map(([ts,...rest]) => [ts.slice(0,19),...rest]), _('No alerts recorded.')));
  }
  function dialog(row) {
   const ip = E('input', {type:'text', 'class':'cbi-input-text', placeholder:_('IPv4 or IPv6'), maxlength:45});
   const ttl = options([['15m',_('15 minutes')],['1h',_('1 hour')],['4h',_('4 hours')],['24h',_('24 hours')]]);
   const error = E('p', {'class':'alert-message error',hidden:true});
   const cancel = button(_('Cancel'), () => ui.hideModal());
   const apply = button(row ? _('Remove ban') : _('Ban'), async () => {
    apply.disabled = cancel.disabled = true;
    try {
     const result = check(await (row ? unban(Number(row[0])) : ban(ip.value.trim(),ttl.value)));
     if (!result.ok) throw new Error(_('No confirmation received.'));
    } catch (e) {
     error.hidden = false; error.textContent = e.message;
     apply.disabled = cancel.disabled = false; return;
    }
    ui.hideModal();
    ui.addNotification(null,E('p',{},_('Decision saved. The firewall will apply it on the next pull.')),'info');
    refresh();
   }, 'cbi-button-negative');
   ui.showModal(row ? _('Remove ban') : _('Ban IP address'), [
    ...(row ? [E('p',{},text(_('Remove the ban on %s from %s?').format(row[1],row[3]))),
     E('p',{},_('Other bans on this address will remain active.'))] :
     [E('p',{},_('Single public IP addresses only. The bouncer configuration determines which connections are affected.')),
      E('label',{},[text(_('IP address') + ' '),ip]), E('p',{},E('label',{},[text(_('Duration') + ' '),ttl]))]),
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
    const prev = button(_('Previous'), () => loadPage(page - 1));
    const next = button(_('Next'), () => loadPage(page + 1));
    prev.disabled = !page; next.disabled = (page + 1)*50 >= data.found;
    const columns = [_('Address'),_('Country'),_('Source'),_('Reason'),_('Time remaining')];
    if (writable) columns.push(_('Action'));
    listing.replaceChildren(table(columns, data.rows.map(row => {
     const cells = [row[1],row[2],row[3],row[4],duration(row[5])];
     if (writable) cells.push(button(_('Unban'), () => dialog(row), 'cbi-button-remove'));
     return cells;
    }), _('No matching bans.')), E('div',{'class':'right'},[
     text(_('Results') + ' ' + (data.found ? (page*50+1)+'–'+(page*50+data.rows.length)+' / ' : '')+number(data.found)+ ' '),
     prev,text(' '),next]));
   } catch(e) { if (id === seq) { listing.textContent = _('Ban list unavailable.'); notify(e); } }
   finally { if (id === seq) listing.removeAttribute('aria-busy'); }
  }
  function refresh() { return Promise.all([health(),incidents(),loadPage(page)]).catch(notify); }
  function filter() { query = search.value.trim(); return loadPage(0); }
  search.addEventListener('keydown', e => { if (e.key === 'Enter') {e.preventDefault();filter();} });
  origin.addEventListener('change',filter);
  const controls = [search,origin,button(_('Search'),filter,'cbi-button-action'),
   button(_('Reset'),()=> {search.value = origin.value = ''; filter();})];
  if (writable) controls.push(button(_('Ban IP address'),()=>dialog(), 'cbi-button-add'));
  const section = (name, children) => E('div', {'class':'cbi-section'},[E('h3',{},text(name)),...children]);
  const root = E('div',{},[E('h2',{},'CrowdSec'),
   section(_('Overview'),[summary,E('p',{'class':'cbi-section-descr'},
    _('Packet counters since the bouncer last started. A listed address may never have tried to connect.')),
    button(_('Refresh'),()=>Promise.all([refresh(),connection()]),'cbi-button-action')]),
   section(_('Ban list'),[E('div',{style:'display:flex;flex-wrap:wrap;gap:.5em;margin-bottom:1em'},controls),listing]),
   section(_('Last 50 alerts'),[history])]);
  refresh(); connection();
  poll.add(() => health().catch(() => { summary.textContent = _('Status unavailable.'); }),15);
  return root;
 }
});
