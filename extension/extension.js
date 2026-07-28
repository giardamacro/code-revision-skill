const vscode = require('vscode');
const fs = require('fs');
const os = require('os');
const path = require('path');

const STATE = path.join(os.homedir(), '.walkmark', 'state.json');

const BLUE = 'rgba(30,144,255,';
const AMBER = 'rgba(255,170,0,';
const GREEN = 'rgba(60,180,90,';

function lineType(bg, ruler) {
  return vscode.window.createTextEditorDecorationType({
    isWholeLine: true,
    backgroundColor: bg,
    overviewRulerColor: ruler,
    overviewRulerLane: vscode.OverviewRulerLane.Right
  });
}

const deco = {
  block: lineType(BLUE + '0.07)', BLUE + '0.4)'),
  focus: lineType(BLUE + '0.24)', BLUE + '0.9)'),
  note: lineType(BLUE + '0.16)', BLUE + '0.7)'),
  finding: lineType(AMBER + '0.20)', AMBER + '0.9)'),
  call: lineType(GREEN + '0.13)', GREEN + '0.7)')
};

const INK = {
  focus: BLUE + '0.95)',
  note: BLUE + '0.95)',
  finding: AMBER + '0.95)',
  call: GREEN + '0.95)'
};

function readState() {
  try {
    return JSON.parse(fs.readFileSync(STATE, 'utf8'));
  } catch (e) {
    return null;
  }
}

function trim(s, n) {
  if (!s) return '';
  s = String(s).replace(/\s+/g, ' ').trim();
  return s.length > n ? s.slice(0, n - 1) + '…' : s;
}

function apply() {
  const st = readState();
  for (const ed of vscode.window.visibleTextEditors) {
    const match =
      st && st.file &&
      path.resolve(ed.document.fileName) === path.resolve(st.file);
    for (const kind of Object.keys(deco)) {
      if (!match) {
        ed.setDecorations(deco[kind], []);
        continue;
      }
      const opts = (st.ranges || [])
        .filter(r => r.kind === kind)
        .map(r => {
          const from = Math.max(0, (r.start | 0) - 1);
          const to = Math.max(from, (r.end | 0) - 1);
          const o = { range: new vscode.Range(from, 0, to, 0) };
          if (r.note) {
            const label = r.label ? r.label + ' · ' : '';
            const extra = Array.isArray(r.more) ? r.more.length : 0;
            o.renderOptions = {
              after: {
                contentText:
                  '   ◂ ' + trim(label + r.note, 90) +
                  (extra ? '  (+' + extra + ')' : ''),
                color: INK[kind] || BLUE + '0.9)',
                fontStyle: 'italic',
                margin: '0 0 0 1em'
              }
            };
            let md = '**walkthrough · ' + (r.label || kind) + '**\n\n' + r.note;
            for (const m of r.more || []) {
              md += '\n\n**' + (m.label || 'note') + '** — ' + m.text;
            }
            o.hoverMessage = new vscode.MarkdownString(md);
          }
          return o;
        });
      ed.setDecorations(deco[kind], opts);
    }
  }
}

function activate(context) {
  try {
    fs.mkdirSync(path.dirname(STATE), { recursive: true });
  } catch (e) { /* best effort */ }
  fs.watchFile(STATE, { interval: 500 }, apply);
  context.subscriptions.push(
    vscode.window.onDidChangeVisibleTextEditors(apply),
    vscode.workspace.onDidChangeTextDocument(apply),
    { dispose: () => fs.unwatchFile(STATE) },
    ...Object.values(deco)
  );
  apply();
}

function deactivate() {}

module.exports = { activate, deactivate };
