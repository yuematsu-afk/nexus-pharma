const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'assets/analytics.js'), 'utf8');

function setup(pathname, base = 'https://nexus-pharma.sasa-eru.com') {
  const handlers = {};
  const formHandlers = {};
  const scripts = [];
  const form = {id: 'contactForm', addEventListener: (name, cb) => { formHandlers[name] = cb; }};
  const window = {location: new URL(pathname, base)};
  const document = {
    title: 'Test', head: {appendChild(script) { scripts.push(script); }}, createElement: () => ({}),
    addEventListener: (name, cb) => { handlers[name] = cb; },
    querySelectorAll: () => [form]
  };
  vm.runInNewContext(source, {window, document, URLSearchParams});
  const events = () => (window.dataLayer || []).filter(args => args[0] === 'event');
  return {handlers, formHandlers, events, scripts, window};
}

for (const base of ['http://127.0.0.1:4176', 'http://localhost:4176',
  'http://192.168.1.10:4176', 'file:///', 'https://example.test',
  'https://nexus-pharma.sasa-eru.com.example.test', 'http://nexus-pharma.sasa-eru.com',
  'https://nexus-pharma.sasa-eru.com:444']) {
  const local = setup('/index.html', base);
  local.window.nexusTrackEvent('generate_lead', {form_id: 'contactForm'});
  assert.equal(local.scripts.length, 0, base);
  assert.equal(local.window.dataLayer, undefined, base);
  assert.equal(Object.keys(local.handlers).length, 0, base);
}
for (const pathname of ['/_preview/index.html', '/_site/fee.html', '/_test-site/index.html', '/_preview']) {
  const preview = setup(pathname);
  assert.equal(preview.scripts.length, 0, pathname);
  assert.equal(preview.window.dataLayer, undefined, pathname);
}
assert.equal(setup('/fee.html').scripts.length, 1, 'Production must load GA4 exactly once');

function click(state, marked) {
  const link = {
    hasAttribute: () => marked,
    getAttribute: () => 'index.html?consult=fee#contact',
    textContent: 'Consult', classList: {contains: () => false}, closest: () => null
  };
  state.handlers.click({target: {closest: () => link}});
}

for (const pathname of ['/', '/index.html']) {
  const state = setup(pathname);
  click(state, true);
  assert.equal(state.events().length, 0, 'Inline home CTA must not be counted twice');
  click(state, false);
  assert.equal(state.events()[0][1], 'cta_click');
}
const state = setup('/fee.html');
click(state, true);
assert.equal(state.events().length, 1, 'Other pages still need global CTA tracking');
state.formHandlers.input({target: {matches: () => false}});
assert.equal(state.events().length, 1);
const field = {matches: () => true, value: 'private@example.test'};
state.formHandlers.input({target: field});
state.formHandlers.change({target: field});
assert.equal(state.events().filter(args => args[1] === 'nexus_form_start').length, 1);
assert.equal(state.events().filter(args => args[1] === 'form_start').length, 0);
assert.ok(!JSON.stringify(state.events()).includes(field.value));

for (const filename of ['index.html', 'professionals.html']) {
  const html = fs.readFileSync(path.join(root, filename), 'utf8');
  for (const match of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)) {
    if (/\bsrc=|application\/ld\+json/i.test(match[1])) continue;
    new vm.Script(match[2], {filename});
  }
}
console.log('Analytics regression checks and inline JavaScript syntax passed.');
