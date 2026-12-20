import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

process.chdir(fileURLToPath(new URL('.', import.meta.url)));
const [task, ...args] = process.argv.slice(2);
const windows = process.platform === 'win32';
const uv = resolve('node_modules', '@dataiku', 'uv-' + process.platform + '-' + process.arch,
                   'bin', windows ? 'uv.exe' : 'uv');
const python = resolve('.runtime', windows ? 'Scripts/python.exe' : 'bin/python');
function run(bin, ...argv) {
  const child = spawnSync(bin, argv, {stdio:'inherit', env:{...process.env, PYTHONUTF8:'1'}});
  if (child.error) throw child.error;
  if (child.status !== 0) process.exit(child.status ?? 1);
}
if (!existsSync(uv)) {
  console.error('Run npm install --include=optional in the QueryCanvas folder first.');
  process.exit(1);
}
if (!existsSync(python)) {
  console.log('Preparing the local runtime. First setup requires internet access.');
  run(uv, 'venv', '--python', '3.12', '.runtime');
}
function install(...options) {
  run(uv, 'pip', 'install', '--python', python, ...options);
}
function dependencies(file) {
  const marker = '.runtime/' + file + '.sha256';
  const hash = createHash('sha256').update(readFileSync(file)).update(readFileSync('requirements.txt')).digest('hex');
  if (existsSync(marker) && readFileSync(marker,'utf8') === hash) return;
  install('-r', file);
  writeFileSync(marker, hash);
}
dependencies('requirements.txt');
if (['test','evaluate','report','verify'].includes(task)) dependencies('requirements-eval.txt');
if (task === 'model') {
  install('--only-binary', ':all:', '--extra-index-url',
    'https://abetlen.github.io/llama-cpp-python/whl/cpu', 'llama-cpp-python==0.3.38');
  run(python, 'download.py');
} else {
  if (!existsSync('canvas.db') && task !== 'seed') run(python,'seed.py');
  const scripts = {
    start:['run.py'], test:['-m','pytest','-q'], seed:['seed.py'],
    evaluate:['evaluate.py'], report:['report.py'], verify:['verify.py'], dashboard:['dashboard.py'], annotate:['annotate.py']
  };
  if (!Object.hasOwn(scripts,task)) throw Error('Unknown command');
  if (task === 'start') console.log('Open QueryCanvas at http://127.0.0.1:8000 — Ctrl+C stops the server.');
  run(python,...scripts[task],...args);
}
