const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'assets/analytics.js'), 'utf8');

function setup(pathname) {
  const handlers = {};
  const formHandlers = {};
  const form = {id: 'contactForm', addEventListener: (name, cb) => { formHandlers[name] = cb; }};
  const window = {location: {pathname, search: '', href: 'https://example.test' + pathname}};
  const document = {
    title: 'Test', head: {appendChild() {}}, createElement: () => ({}),
    addEventListener: (name, cb) => { handlers[name] = cb; },
    querySelectorAll: () => [form]
  };
  vm.runInNewContext(source, {window, document, URLSearchParams});
  const events = () => window.dataLayer.filter(args => args[0] === 'event');
  return {handlers, formHandlers, events};
}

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
assert.equal(state.events().filter(args => args[1] === 'form_start').length, 1);
assert.ok(!JSON.stringify(state.events()).includes(field.value));

for (const filename of ['index.html', 'professionals.html']) {
  const html = fs.readFileSync(path.join(root, filename), 'utf8');
  for (const match of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)) {
    if (/\bsrc=|application\/ld\+json/i.test(match[1])) continue;
    new vm.Script(match[2], {filename});
  }
}
console.log('Analytics regression checks and inline JavaScript syntax passed.');
