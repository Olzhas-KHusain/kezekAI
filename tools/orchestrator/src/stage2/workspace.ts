import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { constants } from 'node:fs';
import { lstat, mkdir, mkdtemp, open, readdir, realpath, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { demoPath, shaSchema } from './contracts.js';

const gitEnvironment = { PATH: '/usr/bin:/bin', GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: '/dev/null',
  GIT_TERMINAL_PROMPT: '0', LC_ALL: 'C' };
const maxFileBytes = 4096;

function execute(binary: string, args: string[], cwd: string, input?: Buffer) {
  const result = spawnSync(binary, args, { cwd, input, env: gitEnvironment, timeout: 5000, maxBuffer: 4 * 1024 * 1024 });
  if (result.error || result.status !== 0) throw new Error('Trusted snapshot operation failed.');
  return result.stdout;
}

async function workspaceManifest(root: string) {
  const files = new Map<string, string>();
  async function walk(directory: string) {
    for (const entry of await readdir(join(root, directory), { withFileTypes: true })) {
      const relative = join(directory, entry.name);
      const path = join(root, relative);
      if (entry.name.toLowerCase() === '.git') throw new Error('Workspace contains Git metadata.');
      const stat = await lstat(path);
      if (stat.isDirectory()) {
        files.set(relative, 'directory:' + stat.mode);
        await walk(relative);
      } else {
        if (!stat.isFile() || stat.nlink !== 1) throw new Error('Workspace contains an unsupported file or link.');
        const file = await open(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
        try {
          const current = await file.stat();
          if (!current.isFile() || current.nlink !== 1) throw new Error('Workspace contains an unsupported file or link.');
          const hash = createHash('sha256');
          for await (const bytes of file.createReadStream({ autoClose: false })) hash.update(bytes);
          files.set(relative, 'file:' + current.mode + ':' + hash.digest('hex'));
        } finally {
          await file.close();
        }
      }
    }
  }
  await walk('');
  return files;
}

function assertApprovedChanges(before: Map<string, string>, after: Map<string, string>) {
  for (const path of new Set([...before.keys(), ...after.keys()])) {
    if (path !== demoPath && before.get(path) !== after.get(path)) {
      throw new Error('Candidate contains an out-of-scope filesystem change.');
    }
  }
}

async function readArtifact(path: string) {
  const handle = await open(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
  try {
    const stat = await handle.stat();
    if (!stat.isFile() || stat.nlink !== 1 || stat.size > maxFileBytes) throw new Error('Invalid candidate artifact.');
    const data = Buffer.alloc(maxFileBytes + 1);
    const { bytesRead } = await handle.read(data, 0, data.length, 0);
    if (bytesRead > maxFileBytes) throw new Error('Candidate artifact exceeded its limit.');
    return new TextDecoder('utf-8', { fatal: true }).decode(data.subarray(0, bytesRead));
  } finally {
    await handle.close();
  }
}

export class FixtureWorkspace {
  private constructor(private readonly source: string, private readonly root: string) {}

  static async open(source: string, root: string) {
    const requested = resolve(root);
    const info = await lstat(requested);
    const base = await realpath(requested);
    const sourcePath = await realpath(source);
    if (base === sourcePath || base.startsWith(sourcePath + '/')) throw new Error('Use a private workspace outside the source checkout.');
    if (!info.isDirectory() || (info.mode & 0o077) !== 0 || info.uid !== process.getuid?.()) {
      throw new Error('Workspace root must be a private directory owned by the operator.');
    }
    return new FixtureWorkspace(sourcePath, base);
  }

  baseSha() {
    return shaSchema.parse(execute('/usr/bin/git', ['rev-parse', '--verify', 'HEAD'], this.source).toString().trim());
  }

  private async snapshot<T>(base: string, operation: (path: string, tree: () => string, changed: (from: string, to: string) => string[]) => Promise<T>) {
    const area = await mkdtemp(join(this.root, 'attempt-'));
    try {
      const path = join(area, 'snapshot');
      const metadata = join(area, 'index');
      await mkdir(path);
      const archive = execute('/usr/bin/git', ['archive', '--format=tar', shaSchema.parse(base)], this.source);
      execute('/usr/bin/tar', ['-xf', '-'], path, archive);
      await workspaceManifest(path);
      execute('/usr/bin/git', ['init', '--bare', '--template=', metadata], area);
      const git = (...args: string[]) => execute('/usr/bin/git', ['--git-dir=' + metadata,
        '--work-tree=' + path, '-c', 'core.hooksPath=/dev/null', ...args], path).toString().trim();
      const tree = () => {
        git('add', '--all', '--');
        return shaSchema.parse(git('write-tree'));
      };
      return await operation(path, tree,
        (from, to) => git('diff-tree', '--no-commit-id', '--no-renames', '-r', '--name-only', '-z', from, to).split('\0').filter(Boolean));
    } finally {
      await rm(area, { recursive: true, force: true });
    }
  }

  async candidate(base: string, previous: string | undefined, edit: (path: string) => Promise<void>) {
    return this.snapshot(base, async (path, tree, changed) => {
      const initial = tree();
      if (previous) await this.restore(path, tree, previous);
      const beforeEdit = tree();
      const manifest = await workspaceManifest(path);
      await edit(path);
      assertApprovedChanges(manifest, await workspaceManifest(path));
      const candidateId = tree();
      const changes = changed(initial, candidateId);
      if (candidateId === beforeEdit || changes.length !== 1 || changes[0] !== demoPath) {
        throw new Error('Candidate does not contain exactly the approved change.');
      }
      const content = await readArtifact(join(path, demoPath));
      const artifact = join(this.root, candidateId);
      try {
        await writeFile(artifact, content, { mode: 0o600, flag: 'wx' });
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== 'EEXIST' || await readArtifact(artifact) !== content) throw error;
      }
      return candidateId;
    });
  }

  private async restore(path: string, tree: () => string, candidateId: string) {
    const target = join(path, demoPath);
    const content = await readArtifact(join(this.root, shaSchema.parse(candidateId)));
    // Demo scope is a new file. The base snapshot cannot redirect writes through a preexisting entry.
    await writeFile(target, content, { flag: 'wx', mode: 0o644 });
    if (tree() !== candidateId) throw new Error('Candidate artifact does not match its Git tree.');
    return target;
  }

  async verify(base: string, candidateId: string) {
    return this.snapshot(base, async (path, tree) => {
      const start = performance.now();
      const target = await this.restore(path, tree, candidateId);
      const content = await readArtifact(target);
      return { id: 'demo-content', passed: content === '# Stage 2 fixture\n\nVerified by the independent check.\n',
        timeMs: Math.ceil(performance.now() - start) };
    });
  }
}
