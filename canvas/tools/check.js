// Logic check for the built pages: every {{hole}} resolves, and every handler runs without throwing.
const fs = require('fs');
const path = require('path');
const dir = path.join(__dirname, '..', 'build', 'project');

class DCLogic {
  constructor(p) { this.props = p || {}; this.state = {}; }
  setState(o) { const n = typeof o === 'function' ? o(this.state) : o; Object.assign(this.state, n); }
}

function load(file) {
  const html = fs.readFileSync(path.join(dir, file), 'utf8');
  const code = html.match(/<script type="text\/x-dc" data-dc-script[^>]*>([\s\S]*?)<\/script>/)[1];
  const tpl = html.match(/<x-dc>([\s\S]*?)<\/x-dc>/)[1];
  const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
  return { Component, tpl };
}

function lookup(pathStr, scopes, vals) {
  const parts = pathStr.split('.');
  let root = parts[0];
  if (/^(true|false|null|\d+)$/.test(root) || root === '$index') return { ok: true };
  let cur, skip = false;
  const scope = [...scopes].reverse().find((s) => s.name === root);
  if (scope) { cur = scope.sample; skip = scope.empty; }
  else if (root in vals) cur = vals[root];
  else return { ok: false, why: 'unknown root ' + root };
  for (let i = 1; i < parts.length; i++) {
    if (skip) return { ok: true };
    if (cur === undefined || cur === null || !(parts[i] in Object(cur))) return { ok: false, why: 'missing ' + parts[i] };
    cur = cur[parts[i]];
  }
  return { ok: true };
}

function checkHoles(file, tpl, vals) {
  const errs = [];
  const re = /<sc-for\s+list="\{\{\s*([^}]+?)\s*\}\}"\s+as="(\w+)"|<\/sc-for>|\{\{\s*([^}]+?)\s*\}\}/g;
  const scopes = [];
  let m;
  while ((m = re.exec(tpl))) {
    if (m[1] !== undefined) {
      const r = lookup(m[1], scopes, vals);
      if (!r.ok) { errs.push(file + ': list ' + m[1] + ' ' + r.why); scopes.push({ name: m[2], sample: undefined, empty: true }); continue; }
      let list = m[1].split('.').reduce((o, k, i) => {
        if (i === 0) { const sc = [...scopes].reverse().find((s) => s.name === k); return sc ? sc.sample : vals[k]; }
        return o === undefined ? undefined : o[k];
      }, undefined);
      const arr = Array.isArray(list) ? list : [];
      scopes.push({ name: m[2], sample: arr[0], empty: arr.length === 0 });
    } else if (m[0] === '</sc-for>') scopes.pop();
    else {
      const r = lookup(m[3], scopes, vals);
      if (!r.ok) errs.push(file + ': {{' + m[3] + '}} ' + r.why);
    }
  }
  return errs;
}

function handlers(obj, out = [], depth = 0) {
  if (depth > 4 || obj === null || typeof obj !== 'object') return out;
  for (const k of Object.keys(obj)) {
    const v = obj[k];
    if (typeof v === 'function') out.push(v);
    else if (Array.isArray(v)) v.forEach((x) => handlers(x, out, depth + 1));
    else if (typeof v === 'object') handlers(v, out, depth + 1);
  }
  return out;
}

let failed = 0;
for (const file of fs.readdirSync(dir).filter((f) => f.endsWith('.dc.html')).sort()) {
  const { Component, tpl } = load(file);
  const c = new Component({});
  const errs = [];
  try {
    let vals = c.renderVals();
    errs.push(...checkHoles(file, tpl, vals));
    for (let round = 0; round < 3; round++) {
      vals = c.renderVals();
      const hs = handlers(vals);
      for (const h of hs) {
        for (const v of ['5', 'x', 'Heating', 'https://example.com/feed.xml', 'Wemolo', 'Customer pays monthly and the installer owns the heat pump.']) {
          try { h({ target: { value: v }, preventDefault() {} }); } catch (e) { errs.push(file + ': handler threw ' + e.message); }
        }
        const after = c.renderVals();
        errs.push(...checkHoles(file, tpl, after).filter((x) => !errs.includes(x)));
      }
    }
  } catch (e) { errs.push(file + ': render threw ' + e.stack.split('\n').slice(0, 3).join(' | ')); }
  const uniq = [...new Set(errs)];
  console.log(file, uniq.length ? 'PROBLEMS' : 'ok');
  uniq.slice(0, 12).forEach((e) => console.log('  ', e));
  failed += uniq.length;
}
process.exit(failed ? 1 : 0);
