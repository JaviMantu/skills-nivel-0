#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const runner = fileURLToPath(new URL('./run.py', import.meta.url));
const result = spawnSync(process.env.DSG_PYTHON || 'python3', [runner, ...process.argv.slice(2)], { stdio: 'inherit' });
if (result.error) { process.stderr.write(`Required Python runtime unavailable: ${result.error.message}\n`); }
process.exit(result.status ?? 1);
