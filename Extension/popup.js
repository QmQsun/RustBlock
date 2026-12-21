const dnr = chrome.declarativeNetRequest;
const el = id => document.getElementById(id);
const zh = chrome.i18n.getUILanguage().startsWith('zh');
const t = (en, cn) => zh ? cn : en;
document.documentElement.lang = zh ? 'zh-CN' : 'en';
el('label').textContent = t('Extra tracker blocking', '加强追踪拦截');
el('about').textContent = t('Applies on all sites. Turn off the extra list if a page breaks. Core filtering stays on.',
    '全局设置。页面异常时可先关闭补充规则，保留基础过滤。');
el('version').textContent = t('Filter lists', '过滤清单') + ' · v' + chrome.runtime.getManifest().version;
// The build supplies a public PayPal link unless disabled by the builder.
const supportUrl = '';
if (supportUrl) {
  el('sponsor').textContent = t('Support RustBlock via PayPal ↗', '通过 PayPal 赞助 RustBlock ↗');
  el('optional').textContent = t('Optional. All features are free.', '自愿赞助，所有功能均免费。');
  el('sponsor').onclick = () => window.open(supportUrl, '_blank', 'noopener,noreferrer');
  el('support').hidden = false;
}
const reload = t('Reload affected pages to apply.', '刷新相关页面后生效。');
const error = t('Could not apply settings. Reopen RustBlock and try again.', '设置失败，请重新打开扩展重试。');

async function change(update) {
  document.querySelectorAll('button,input').forEach(node => node.disabled = true);
  try {
    await update();
    el('note').textContent = reload;
  } catch {
    el('note').textContent = error;
  }
  await render().catch(() => el('note').textContent = error);
}

async function render() {
  const [[tab], rules, enabled] = await Promise.all([
    chrome.tabs.query({active: true, currentWindow: true}),
    dnr.getDynamicRules(), dnr.getEnabledRulesets()
  ]);
  const host = /^https?:/.test(tab?.url || '') ? new URL(tab.url).hostname : '';
  const domain = rule => rule.condition.requestDomains[0];
  const matches = rules.filter(r => host === domain(r) || host.endsWith('.' + domain(r)));
  const active = enabled.includes('network');
  el('host').textContent = host;
  el('status').textContent = !active ? t('Core unavailable','基础规则未启用') :
    !host ? '' : matches.length ? t('Paused','已暂停') : t('Filtering','过滤中');
  const toggle = el('toggle');
  toggle.disabled = !host;
  toggle.textContent = !host ? t('Open an HTTP or HTTPS page','请在普通网页中打开') :
    matches.length ? t('Resume filtering','恢复过滤') : t('Pause on this site','在此网站暂停');
  el('scope').textContent = !host ? '' : matches.length ?
    t('Resumes on these domains and their subdomains: ', '恢复以下域名及其子域名的过滤：') + matches.map(domain).join(', ') :
    t('Also pauses on subdomains.', '同时暂停该域名下的子域名。');
  toggle.onclick = () => change(() => dnr.updateDynamicRules(matches.length ?
    {removeRuleIds: matches.map(r => r.id)} :
    {addRules: [{id: 1 + Math.max(0,...rules.map(r => r.id)), priority: 100,
      action: {type:'allowAllRequests'},condition: {requestDomains:[host],resourceTypes:['main_frame']}}]}));
  const extra = el('extra');
  extra.checked = enabled.includes('light');
  extra.disabled = false;
  extra.onchange = () => change(() => dnr.updateEnabledRulesets(
    extra.checked ? {enableRulesetIds:['light']} : {disableRulesetIds:['light']}));
  el('summary').textContent = t('Paused sites','已暂停的网站') + ' · ' + rules.length;
  el('sites').replaceChildren();
  for (const rule of rules) {
    const row = document.createElement('div');
    row.className = 'item';
    row.textContent = domain(rule);
    const button = document.createElement('button');
    button.textContent = t('Remove','移除');
    button.onclick = () => change(() => dnr.updateDynamicRules({removeRuleIds:[rule.id]}));
    row.append(button);
    el('sites').append(row);
  }
}
fetch('lists.json').then(r => r.json()).then(lists => {
  el('info').textContent = lists.map(x => x.name + ' · ' + x.version).join('\n');
}).catch(() => el('info').textContent = t('List details unavailable','清单详情不可用'));
render().catch(() => el('note').textContent = error);
