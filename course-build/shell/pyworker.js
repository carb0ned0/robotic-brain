/* Python worker for Build a Robot Brain.
   Runs Pyodide (CPython compiled to WebAssembly) off the main thread, so the page never freezes.
   Messages in:  {id, op, ...}   ops: init, run, tests, demo, zip
   Messages out: {id, kind: 'out'|'err'|'status'|'done'|'fail', ...} */
let py = null;
let originals = null;          // path -> text, the course's project files as shipped
let curId = null;
let stdinLines = [];
const PROJ = '/home/pyodide/projects';
const dec = new TextDecoder();

function post(kind, data) { self.postMessage(Object.assign({id: curId, kind: kind}, data || {})); }

const HELPER = String.raw`
import sys, os, io, time, json, traceback, runpy, zipfile, base64
from pathlib import Path
PROJ = '/home/pyodide/projects'
_ns = {}

def _forget_project_modules():
    for name in list(sys.modules):
        f = getattr(sys.modules[name], '__file__', None) or ''
        if f.startswith(PROJ) or f.startswith('/home/pyodide/work'):
            del sys.modules[name]

def _html_after(folder, t0):
    found = []
    for p in Path(folder).rglob('*.html'):
        try:
            if p.stat().st_mtime >= t0 - 1:
                found.append({'path': str(p), 'name': p.name, 'html': p.read_text(encoding='utf-8', errors='replace')})
        except OSError:
            pass
    return found[:6]

def _print_tb(skip_internal=True):
    et, ev, tb = sys.exc_info()
    lines = traceback.format_exception(et, ev, tb)
    keep = [l for l in lines if '/home/pyodide/_brb.py' not in l and '/_pyodide/' not in l]
    sys.stderr.write(''.join(keep))

def reset(session=None):
    _forget_project_modules()
    if session is None:
        _ns.clear()
    else:
        _ns.pop(session, None)

def run_code(code, session, cwd, filename='<code>', mode='exec'):
    ns = _ns.setdefault(session, {'__name__': '__main__', '__builtins__': __builtins__})
    os.makedirs(cwd, exist_ok=True)
    if cwd not in sys.path:
        sys.path.insert(0, cwd)
    old = os.getcwd(); os.chdir(cwd)
    t0 = time.time(); ok = True
    try:
        if mode == 'single':
            try:
                c = compile(code, filename, 'eval')
                v = eval(c, ns)
                if v is not None:
                    ns['_'] = v
                    print(repr(v))
            except SyntaxError:
                exec(compile(code, filename, 'exec'), ns)
        else:
            exec(compile(code, filename, 'exec'), ns)
    except SystemExit:
        pass
    except BaseException:
        ok = False
        _print_tb()
    finally:
        sys.stdout.flush(); sys.stderr.flush()
        os.chdir(old)
    return json.dumps({'ok': ok, 'secs': round(time.time() - t0, 3), 'reports': _html_after(cwd, t0)})

def run_file(path, cwd):
    sys.argv = [path]
    old = os.getcwd(); os.chdir(cwd); t0 = time.time(); ok = True
    _forget_project_modules()
    try:
        runpy.run_path(path, run_name='__main__')
    except SystemExit:
        pass
    except BaseException:
        ok = False; _print_tb()
    finally:
        sys.stdout.flush(); sys.stderr.flush(); os.chdir(old)
    return json.dumps({'ok': ok, 'secs': round(time.time() - t0, 3), 'reports': _html_after(cwd, t0)})

def run_tests(pdir, solution=False, verbose=False):
    saved_path, saved_cwd = list(sys.path), os.getcwd()
    _forget_project_modules()
    if PROJ not in sys.path:
        sys.path.insert(0, PROJ)
    t0 = time.time(); code = 2
    try:
        import check
        code = check.run_inner(Path(pdir), solution, verbose)
    except BaseException:
        _print_tb()
    finally:
        sys.stdout.flush(); sys.stderr.flush()
        sys.path[:] = saved_path; os.chdir(saved_cwd)
        _forget_project_modules()
    return json.dumps({'code': code, 'secs': round(time.time() - t0, 3)})

def run_demo(pdir, solution=False):
    saved_path, saved_cwd = list(sys.path), os.getcwd()
    _forget_project_modules()
    demo = str(Path(pdir) / 'demo.py')
    sys.argv = [demo] + (['--solution'] if solution else [])
    t0 = time.time(); ok = True
    os.chdir(PROJ)
    try:
        runpy.run_path(demo, run_name='__main__')
    except SystemExit:
        pass
    except BaseException:
        ok = False; _print_tb()
    finally:
        sys.stdout.flush(); sys.stderr.flush()
        sys.path[:] = saved_path; os.chdir(saved_cwd)
        _forget_project_modules()
    return json.dumps({'ok': ok, 'secs': round(time.time() - t0, 3), 'reports': _html_after(str(Path(pdir) / 'out'), t0)})

def make_zip(pdir_name):
    buf = io.BytesIO()
    root = Path(PROJ)
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob('*')):
            rel = p.relative_to(root)
            parts = rel.parts
            if p.is_dir() or '__pycache__' in parts or 'out' in parts:
                continue
            if parts[0] in ('check.py', 'README.md') or parts[0] == 'robolib' or parts[0] == pdir_name:
                z.write(p, 'projects/' + str(rel))
    return base64.b64encode(buf.getvalue()).decode()
`;

function writeTree(files) {
  for (const path in files) {
    const full = PROJ + '/' + path;
    py.FS.mkdirTree(full.slice(0, full.lastIndexOf('/')));
    py.FS.writeFile(full, files[path]);
  }
}
/* Put a project's files back to the shipped versions, then lay the learner's saved files on top. */
function prepareProject(dir, userFiles) {
  const prefix = dir + '/';
  const orig = {};
  for (const p in originals) if (p.indexOf(prefix) === 0) orig[p] = originals[p];
  writeTree(orig);
  if (userFiles) {
    const mine = {};
    for (const p in userFiles) mine[prefix + p] = userFiles[p];
    writeTree(mine);
  }
}

async function init(msg) {
  if (py) return {ready: true};
  post('status', {text: 'Starting Python…'});
  const mod = await import(msg.base + 'py/pyodide.mjs');
  py = await mod.loadPyodide({indexURL: msg.base + 'py/', fullStdLib: false});
  py.setStdout({write: (buf) => { post('out', {text: dec.decode(buf)}); return buf.length; }});
  py.setStderr({write: (buf) => { post('err', {text: dec.decode(buf)}); return buf.length; }});
  py.setStdin({stdin: () => (stdinLines.length ? stdinLines.shift() : null)});
  post('status', {text: 'Loading the course projects…'});
  const r = await fetch(msg.base + 'projects.json');
  originals = await r.json();
  py.FS.mkdirTree(PROJ);
  writeTree(originals);
  py.FS.mkdirTree('/home/pyodide/work');
  py.FS.writeFile('/home/pyodide/_brb.py', HELPER);
  py.runPython("import sys\nsys.path.insert(0, '/home/pyodide')\nsys.path.insert(1, '" + PROJ + "')\nimport _brb\nsys.dont_write_bytecode = True");
  return {ready: true, version: py.version, python: py.runPython('import sys; sys.version.split()[0]')};
}

function call(fn, args) {
  const f = py.pyimport('_brb')[fn];
  const res = f.callKwargs(args);
  f.destroy && f.destroy();
  return typeof res === 'string' && res.charAt(0) === '{' ? JSON.parse(res) : res;
}

self.onmessage = async (e) => {
  const msg = e.data;
  curId = msg.id;
  try {
    let result;
    if (msg.op === 'init') result = await init(msg);
    else {
      if (!py) throw new Error('Python is not started');
      stdinLines = (msg.stdin || '').length ? msg.stdin.replace(/\r/g, '').split('\n') : [];
      if (msg.op === 'run') {
        if (msg.files) { // playground files live in /home/pyodide/work/<folder>
          for (const p in msg.files) { const full = msg.cwd + '/' + p; py.FS.mkdirTree(full.slice(0, full.lastIndexOf('/'))); py.FS.writeFile(full, msg.files[p]); }
        }
        if (msg.reset) call('reset', {session: msg.session});
        result = msg.file ? call('run_file', {path: msg.cwd + '/' + msg.file, cwd: msg.cwd})
          : call('run_code', {code: msg.code, session: msg.session, cwd: msg.cwd, filename: msg.filename || '<code>', mode: msg.mode || 'exec'});
      } else if (msg.op === 'tests') {
        prepareProject(msg.dir, msg.files);
        result = call('run_tests', {pdir: PROJ + '/' + msg.dir, solution: !!msg.solution, verbose: !!msg.verbose});
      } else if (msg.op === 'demo') {
        prepareProject(msg.dir, msg.files);
        result = call('run_demo', {pdir: PROJ + '/' + msg.dir, solution: !!msg.solution});
      } else if (msg.op === 'zip') {
        prepareProject(msg.dir, msg.files);
        result = {b64: call('make_zip', {pdir_name: msg.dir})};
      } else if (msg.op === 'reset') {
        call('reset', {session: msg.session || null}); result = {};
      } else throw new Error('unknown op ' + msg.op);
    }
    post('done', {result: result});
  } catch (err) {
    post('fail', {error: String(err && err.message || err)});
  }
};
