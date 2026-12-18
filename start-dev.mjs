import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = __dirname;
const backendDir = path.join(rootDir, 'backend');
const frontendDir = path.join(rootDir, 'frontend');

const isWin = process.platform === 'win32';
const pythonBin = isWin
  ? path.join(backendDir, '.venv', 'Scripts', 'python.exe')
  : path.join(backendDir, '.venv', 'bin', 'python');
const viteBin = path.join(frontendDir, 'node_modules', 'vite', 'bin', 'vite.js');
const rootEnvPath = path.join(rootDir, '.env');

function log(tag, text) {
  const lines = String(text).split(/\r?\n/).filter(Boolean);
  for (const line of lines) {
    console.log(`[${tag}] ${line}`);
  }
}

if (!fs.existsSync(pythonBin)) {
  log('LAUNCHER', `Backend venv not found at ${pythonBin}. Starting frontend only.`);
} else {
  if (fs.existsSync(rootEnvPath)) {
    log('ALEMBIC', 'Checking PostgreSQL migrations...');
    const mig = spawnSync(pythonBin, ['-m', 'alembic', 'upgrade', 'head'], {
      cwd: backendDir,
      encoding: 'utf-8',
    });
    if (mig.status === 0) {
      log('ALEMBIC', 'Database schema is up to date.');
    } else {
      log('ALEMBIC', 'Migration skipped/failed (check root .env PostgreSQL credentials).');
      if (mig.stderr) log('ALEMBIC', mig.stderr.trim());
    }
  } else {
    log('BACKEND', 'Root .env not found yet — copy .env.example to .env to connect PostgreSQL.');
  }
}

const children = [];

function startProcess(tag, command, args, cwd) {
  const child = spawn(command, args, {
    cwd,
    stdio: ['inherit', 'pipe', 'pipe'],
  });
  child.stdout.on('data', (chunk) => log(tag, chunk));
  child.stderr.on('data', (chunk) => log(tag, chunk));
  child.on('exit', (code) => {
    log(tag, `Exited with code ${code ?? 0}`);
  });
  children.push(child);
  return child;
}

if (fs.existsSync(pythonBin)) {
  log('LAUNCHER', 'Starting FastAPI backend on http://localhost:8000 ...');
  startProcess(
    'BACKEND',
    pythonBin,
    ['run.py', '--reload', '--port', '8000'],
    backendDir
  );
}

log('LAUNCHER', 'Starting React Vite frontend on http://localhost:5173 ...');
startProcess('FRONTEND', process.execPath, [viteBin], frontendDir);

function shutdown() {
  log('LAUNCHER', 'Shutting down backend and frontend...');
  for (const child of children) {
    if (!child.killed && child.pid) {
      if (isWin) {
        spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
      } else {
        child.kill('SIGTERM');
      }
    }
  }
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
